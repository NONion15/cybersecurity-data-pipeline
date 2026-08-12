import logging
from dataclasses import dataclass

logger = logging.getLogger('consumer.metrics')

@dataclass
class PipelineMetrics:
    """
    Tracks pipeline processing counters so the consumer can report its health and progress.
    """
    received: int = 0
    valid: int = 0
    quarantined: int = 0
    alerts_created: int = 0
    storage_writes: int = 0
    storage_failures: int = 0
    malformed_json: int = 0

    def increment(self, counter_name: str, amount: int = 1) -> None:
        """
        Increments the specified counter by the given amount.
        
        Args:
            counter_name: The name of the counter to increment.
            amount: The amount to increment by (default is 1).
            
        Raises:
            ValueError: If the counter_name is not a valid counter.
        """
        if not hasattr(self, counter_name):
            raise ValueError(f"Invalid counter: {counter_name}")
        setattr(self, counter_name, getattr(self, counter_name) + amount)

    def summary(self) -> dict:
        """
        Returns all counters as a dictionary.
        
        Returns:
            dict: A dictionary containing the current values of all counters.
        """
        return {
            'received': self.received,
            'valid': self.valid,
            'quarantined': self.quarantined,
            'alerts_created': self.alerts_created,
            'storage_writes': self.storage_writes,
            'storage_failures': self.storage_failures,
            'malformed_json': self.malformed_json
        }

    def log_summary(self) -> None:
        """
        Logs all counters at INFO level in a clear, readable format.
        """
        summary_str = (
            "\n--- Pipeline Metrics ---\n"
            f"  Events received:     {self.received}\n"
            f"  Valid events:        {self.valid}\n"
            f"  Quarantined events:  {self.quarantined}\n"
            f"  Malformed JSON:      {self.malformed_json}\n"
            f"  Alerts created:      {self.alerts_created}\n"
            f"  Storage writes:      {self.storage_writes}\n"
            f"  Storage failures:    {self.storage_failures}\n"
            "---"
        )
        logger.info(summary_str)

    def log_periodic(self, every_n: int = 50) -> None:
        """
        Logs the summary periodically based on the number of received events.
        
        Args:
            every_n: Log summary every N received events (default is 50).
        """
        if self.received % every_n == 0 and self.received > 0:
            self.log_summary()
