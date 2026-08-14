import abc
import json
import logging
import os
import subprocess
import time
from pathlib import Path
from typing import Optional, List, Dict, Any

logger = logging.getLogger("consumer.storage")

class StorageBackend(abc.ABC):
    """Abstract base class for storage backends."""
    
    @property
    @abc.abstractmethod
    def mode_name(self) -> str:
        """Return the name of the storage mode."""
        pass
        
    @abc.abstractmethod
    def write_events(self, events: List[Dict[str, Any]], event_date: str, event_type: str) -> bool:
        """Write events to storage."""
        pass
        
    @abc.abstractmethod
    def write_quarantine(self, records: List[Dict[str, Any]], event_date: str) -> bool:
        """Write quarantine records to storage."""
        pass
        
    @abc.abstractmethod
    def write_alerts(self, alerts: List[Dict[str, Any]], event_date: str) -> bool:
        """Write alerts to storage."""
        pass
        
    @abc.abstractmethod
    def read_events(self, event_date: Optional[str], event_type: Optional[str], limit: int) -> List[Dict[str, Any]]:
        """Read events from storage."""
        pass
        
    @abc.abstractmethod
    def read_quarantine(self, event_date: Optional[str], limit: int) -> List[Dict[str, Any]]:
        """Read quarantine records from storage."""
        pass
        
    @abc.abstractmethod
    def read_alerts(self, event_date: Optional[str], limit: int) -> List[Dict[str, Any]]:
        """Read alerts from storage."""
        pass


class LocalStorage(StorageBackend):
    """Local filesystem storage backend."""
    
    def __init__(self, base_path: Optional[str] = None):
        if base_path is None:
            base_path = os.environ.get("LOCAL_DATA_PATH", "./data")
        self.base_path = Path(base_path)
        
    @property
    def mode_name(self) -> str:
        return "local"
        
    def _write_jsonl(self, path: Path, data: List[Dict[str, Any]]) -> bool:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                for item in data:
                    f.write(json.dumps(item) + "\n")
            return True
        except Exception as e:
            logger.error(f"Failed to write to local storage {path}: {e}")
            return False

    def write_events(self, events: List[Dict[str, Any]], event_date: str, event_type: str) -> bool:
        batch_id = int(time.time())
        path = self.base_path / "raw" / f"event_date={event_date}" / f"event_type={event_type}" / f"batch_{batch_id}.jsonl"
        return self._write_jsonl(path, events)
        
    def write_quarantine(self, records: List[Dict[str, Any]], event_date: str) -> bool:
        batch_id = int(time.time())
        path = self.base_path / "quarantine" / f"event_date={event_date}" / f"batch_{batch_id}.jsonl"
        return self._write_jsonl(path, records)
        
    def write_alerts(self, alerts: List[Dict[str, Any]], event_date: str) -> bool:
        batch_id = int(time.time())
        path = self.base_path / "alerts" / f"event_date={event_date}" / f"batch_{batch_id}.jsonl"
        return self._write_jsonl(path, alerts)
        
    def _read_jsonl_dir(self, dir_path: Path, limit: int) -> List[Dict[str, Any]]:
        results = []
        if not dir_path.exists():
            return results
            
        try:
            jsonl_files = sorted(list(dir_path.rglob("*.jsonl")), key=lambda p: p.stat().st_mtime, reverse=True)[:50]
            for file_path in jsonl_files:
                if len(results) >= limit:
                    break
                with open(file_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            try:
                                results.append(json.loads(line))
                            except json.JSONDecodeError:
                                logger.warning(f"Failed to decode JSON in {file_path}")
                            if len(results) >= limit:
                                break
            return results
        except Exception as e:
            logger.error(f"Failed to read from local storage {dir_path}: {e}")
            return results

    def read_events(self, event_date: Optional[str], event_type: Optional[str], limit: int) -> List[Dict[str, Any]]:
        path = self.base_path / "raw"
        if event_date:
            path = path / f"event_date={event_date}"
            if event_type:
                path = path / f"event_type={event_type}"
            return self._read_jsonl_dir(path, limit)

        # No date filter — scan all date partitions.
        if event_type:
            # Scan all event_date=* dirs for matching event_type subdirs.
            results: List[Dict[str, Any]] = []
            if path.exists():
                for date_dir in sorted(path.iterdir(), reverse=True):
                    if date_dir.is_dir() and date_dir.name.startswith("event_date="):
                        type_dir = date_dir / f"event_type={event_type}"
                        results.extend(self._read_jsonl_dir(type_dir, limit - len(results)))
                        if len(results) >= limit:
                            break
            return results[:limit]

        return self._read_jsonl_dir(path, limit)
        
    def read_quarantine(self, event_date: Optional[str], limit: int) -> List[Dict[str, Any]]:
        path = self.base_path / "quarantine"
        if event_date:
            path = path / f"event_date={event_date}"
        return self._read_jsonl_dir(path, limit)
        
    def read_alerts(self, event_date: Optional[str], limit: int) -> List[Dict[str, Any]]:
        path = self.base_path / "alerts"
        if event_date:
            path = path / f"event_date={event_date}"
        return self._read_jsonl_dir(path, limit)


class HdfsStorage(StorageBackend):
    """HDFS storage backend."""
    
    def __init__(self, base_path: Optional[str] = None):
        if base_path is None:
            base_path = os.environ.get("HDFS_BASE_PATH", "/cybersec")
        self.base_path = base_path
        
    @property
    def mode_name(self) -> str:
        return "hdfs"
        
    def _run_hdfs_cmd(self, args: List[str]) -> subprocess.CompletedProcess:
        return subprocess.run(["hdfs", "dfs"] + args, capture_output=True, text=True, check=True)

    def _write_jsonl(self, hdfs_path: str, data: List[Dict[str, Any]]) -> bool:
        temp_file = Path(f"/tmp/hdfs_upload_{int(time.time())}_{os.getpid()}.jsonl")
        try:
            # Create local temp file
            with open(temp_file, "w", encoding="utf-8") as f:
                for item in data:
                    f.write(json.dumps(item) + "\n")
            
            # Create HDFS directory
            hdfs_dir = os.path.dirname(hdfs_path)
            try:
                self._run_hdfs_cmd(["-mkdir", "-p", hdfs_dir])
            except subprocess.CalledProcessError:
                pass
                
            # Put file to HDFS
            self._run_hdfs_cmd(["-put", str(temp_file), hdfs_path])
            return True
        except Exception as e:
            logger.error(f"Failed to write to HDFS path {hdfs_path}: {e}")
            return False
        finally:
            if temp_file.exists():
                try:
                    temp_file.unlink()
                except OSError:
                    pass

    def write_events(self, events: List[Dict[str, Any]], event_date: str, event_type: str) -> bool:
        batch_id = int(time.time())
        path = f"{self.base_path}/raw/event_date={event_date}/event_type={event_type}/batch_{batch_id}.jsonl"
        return self._write_jsonl(path, events)
        
    def write_quarantine(self, records: List[Dict[str, Any]], event_date: str) -> bool:
        batch_id = int(time.time())
        path = f"{self.base_path}/quarantine/event_date={event_date}/batch_{batch_id}.jsonl"
        return self._write_jsonl(path, records)
        
    def write_alerts(self, alerts: List[Dict[str, Any]], event_date: str) -> bool:
        batch_id = int(time.time())
        path = f"{self.base_path}/alerts/event_date={event_date}/batch_{batch_id}.jsonl"
        return self._write_jsonl(path, alerts)
        
    def _read_jsonl_hdfs(self, hdfs_dir: str, limit: int) -> List[Dict[str, Any]]:
        results = []
        try:
            try:
                ls_output = self._run_hdfs_cmd(["-ls", hdfs_dir])
            except subprocess.CalledProcessError:
                return results
                
            files = []
            for line in ls_output.stdout.splitlines():
                parts = line.split()
                if len(parts) >= 8 and parts[-1].endswith(".jsonl"):
                    files.append(parts[-1])
                    
            for file_path in files:
                if len(results) >= limit:
                    break
                try:
                    cat_output = self._run_hdfs_cmd(["-cat", file_path])
                    for line in cat_output.stdout.splitlines():
                        line = line.strip()
                        if line:
                            try:
                                results.append(json.loads(line))
                            except json.JSONDecodeError:
                                pass
                            if len(results) >= limit:
                                break
                except subprocess.CalledProcessError as e:
                    logger.error(f"Failed to read HDFS file {file_path}: {e}")
                    
            return results
        except Exception as e:
            logger.error(f"Failed to read from HDFS {hdfs_dir}: {e}")
            return results

    def read_events(self, event_date: Optional[str], event_type: Optional[str], limit: int) -> List[Dict[str, Any]]:
        path = f"{self.base_path}/raw"
        if event_date:
            path += f"/event_date={event_date}"
        if event_type:
            path += f"/event_type={event_type}"
        return self._read_jsonl_hdfs(path, limit)
        
    def read_quarantine(self, event_date: Optional[str], limit: int) -> List[Dict[str, Any]]:
        path = f"{self.base_path}/quarantine"
        if event_date:
            path += f"/event_date={event_date}"
        return self._read_jsonl_hdfs(path, limit)
        
    def read_alerts(self, event_date: Optional[str], limit: int) -> List[Dict[str, Any]]:
        path = f"{self.base_path}/alerts"
        if event_date:
            path += f"/event_date={event_date}"
        return self._read_jsonl_hdfs(path, limit)


def create_storage() -> StorageBackend:
    """Factory to create storage backend based on configuration."""
    mode = os.environ.get("STORAGE_MODE", "local").lower()
    
    if mode == "hdfs":
        try:
            subprocess.run(["hdfs", "dfs", "-ls", "/"], capture_output=True, check=True)
            logger.info("Storage mode initialized: hdfs")
            return HdfsStorage()
        except Exception as e:
            logger.warning(f"HDFS mode requested but HDFS check failed ({e}). Falling back to local storage.")
            mode = "local"
            
    if mode == "local":
        logger.info("Storage mode initialized: local")
        return LocalStorage()
        
    logger.warning(f"Unknown storage mode: {mode}. Falling back to local storage.")
    return LocalStorage()
