# ============================================================
# IMPORTS
# ============================================================

# KafkaConsumer receives messages from Kafka.
# json allows us to work with JSON data.
# time gives each processed batch a unique timestamp-based filename.
# subprocess allows Python to execute Hadoop HDFS commands.
# os is used for temporary file management.

from kafka import KafkaConsumer
import json
import time
import subprocess
import os


# ============================================================
# KAFKA CONSUMER CONFIGURATION
# ============================================================

# Connect to the Kafka broker and subscribe to the
# security-events topic.

consumer = KafkaConsumer(
    "security-events",

    # Kafka is running locally on port 9092.
    bootstrap_servers="localhost:9092",

    # Give this consumer a group name.
    # Kafka uses consumer groups to distribute messages
    # between multiple consumers.
    group_id="security-consumers",

    # If this consumer has no previous saved position,
    # start reading from the earliest available message.
    auto_offset_reset="earliest",

    # Convert Kafka's JSON bytes back into a Python dictionary.
    value_deserializer=lambda x: json.loads(
        x.decode("utf-8")
    )
)


# ============================================================
# BUFFER CONFIGURATION
# ============================================================

# The buffer temporarily stores security events
# received from Kafka in memory.

buffer = []

# Once the buffer contains 10 events,
# those events are processed together as one batch.

batch_size = 10


# ============================================================
# HDFS CONFIGURATION
# ============================================================

# This is the directory inside Hadoop HDFS where our
# cybersecurity data will be stored.

hdfs_directory = "/security-data"


# ============================================================
# CREATE HDFS DIRECTORY
# ============================================================

# Make sure /security-data exists in HDFS.
#
# - hdfs       -> Hadoop filesystem command
# - dfs        -> use HDFS commands
# - -mkdir     -> create a directory
# - -p         -> don't fail if the directory already exists

subprocess.run(
    [
        "hdfs",
        "dfs",
        "-mkdir",
        "-p",
        hdfs_directory
    ],
    check=True
)

print("HDFS directory ready:", hdfs_directory)


# ============================================================
# RECEIVE KAFKA EVENTS
# ============================================================

# The consumer continuously waits for new messages from Kafka.

for message in consumer:

    # --------------------------------------------------------
    # GET THE EVENT
    # --------------------------------------------------------

    # message.value contains the Python dictionary
    # created by our producer.

    event = message.value


    # --------------------------------------------------------
    # ADD EVENT TO THE BUFFER
    # --------------------------------------------------------

    # Store the incoming event temporarily in memory.

    buffer.append(event)

    print("Received:", event)


    # --------------------------------------------------------
    # CHECK WHETHER THE BUFFER IS FULL
    # --------------------------------------------------------

    # Once the buffer contains 10 events,
    # we process those events together as one batch.

    if len(buffer) >= batch_size:

        # ----------------------------------------------------
        # CREATE A UNIQUE TEMPORARY FILE NAME
        # ----------------------------------------------------

        # The batch is temporarily stored on the local machine
        # before being uploaded into HDFS.

        timestamp = int(time.time())

        local_file = f"/tmp/security_batch_{timestamp}.json"

        hdfs_file = (
            f"{hdfs_directory}/"
            f"security_batch_{timestamp}.json"
        )


        # ----------------------------------------------------
        # WRITE THE BATCH TO A TEMPORARY LOCAL JSON FILE
        # ----------------------------------------------------

        # The buffer currently contains 10 events.
        #
        # We write those events into one JSON file.
        #
        # This file is temporary. The permanent storage
        # destination is HDFS.

        with open(local_file, "w") as file:

            json.dump(
                buffer,
                file,
                indent=4
            )


        print("Local batch created:", local_file)


        # ----------------------------------------------------
        # UPLOAD THE BATCH TO HDFS
        # ----------------------------------------------------

        # hdfs dfs -put copies the temporary local JSON file
        # into the HDFS security-data directory.

        subprocess.run(
            [
                "hdfs",
                "dfs",
                "-put",
                local_file,
                hdfs_file
            ],
            check=True
        )


        print("Batch uploaded to HDFS:", hdfs_file)


        # ----------------------------------------------------
        # DELETE THE TEMPORARY LOCAL FILE
        # ----------------------------------------------------

        # The batch is now stored in HDFS, so we no longer
        # need the temporary local copy.

        os.remove(local_file)

        print("Temporary file removed:", local_file)


        # ----------------------------------------------------
        # CLEAR THE BUFFER
        # ----------------------------------------------------

        # Remove the processed events from the buffer.
        #
        # The consumer can now start collecting the next
        # group of events.

        buffer = []

        print("Buffer cleared. Waiting for next 10 events...")
