# ============================================================
# IMPORTS
# ============================================================

# KafkaProducer allows Python to send messages to Kafka.
# json converts Python dictionaries into JSON.
# random generates simulated security events.
# time allows us to wait between events.
# datetime gives each event a UTC timestamp.

from kafka import KafkaProducer
import json
import random
import time
from datetime import datetime, timezone


# ============================================================
# KAFKA PRODUCER CONFIGURATION
# ============================================================

# Connect our Python program to the Kafka broker.
#
# localhost:9092 means Kafka is running on this computer
# on port 9092.

producer = KafkaProducer(
    bootstrap_servers="localhost:9092",

    # Kafka messages need to be converted into bytes.
    # First convert the dictionary to JSON,
    # then encode it into UTF-8 bytes.
    value_serializer=lambda data: json.dumps(data).encode("utf-8")
)


# ============================================================
# KAFKA TOPIC
# ============================================================

# All cybersecurity events will be sent
# to this Kafka topic.

topic = "security-events"


# ============================================================
# FAKE USERS
# ============================================================

# These simulate users inside an organization.
#
# They are synthetic users, not real personal data.

users = [
    "user_001",
    "user_002",
    "user_003",
    "user_004"
]


# ============================================================
# SECURITY EVENT TYPES
# ============================================================

# These are the EXACT event_type values
# defined in the project schema.

event_types = [
    "login_success",
    "login_failure",
    "network_activity",
    "server_error",
    "suspicious_behavior"
]


# ============================================================
# SOURCE SYSTEMS
# ============================================================

# These simulate systems that can generate
# cybersecurity events.

sources = [
    "web_server",
    "database_server",
    "firewall",
    "authentication_server",
    "application_server"
]


# ============================================================
# DEVICE IDS
# ============================================================

# These simulate identifiers assigned to devices.

devices = [
    "DEV-001",
    "DEV-002",
    "DEV-003",
    "DEV-004",
    "DEV-005"
]


# ============================================================
# EVENT ID COUNTER
# ============================================================

# This counter gives every event a unique ordered ID.

#
# EVT-000001
# EVT-000002
# EVT-000003
# ...

event_counter = 1


# ============================================================
# CONTINUOUS EVENT GENERATION
# ============================================================

# The while loop continuously creates security events.
#
# This simulates systems continuously producing
# security events.

while True:

    # --------------------------------------------------------
    # GENERATE BASIC EVENT INFORMATION
    # --------------------------------------------------------

    # Select the type of security event.

    event_type = random.choice(event_types)


    # Select the synthetic user associated with the event.

    user_id = random.choice(users)


    # Generate a SYNTHETIC IP address.

    ip_address = f"192.168.1.{random.randint(1, 255)}"


    # Select the device associated with the event.

    device_id = random.choice(devices)


    # Select the system that generated the event.

    source = random.choice(sources)


    # --------------------------------------------------------
    # DETERMINE EVENT SEVERITY
    # --------------------------------------------------------

    # The PDF allows only:
    #
    # info
    # warning
    # high
    # critical
    #
    # These are the only severity values
    # the producer will generate.

    if event_type == "login_failure":

        severity = random.choice([
            "warning",
            "high"
        ])

    elif event_type == "server_error":

        severity = random.choice([
            "warning",
            "high"
        ])

    elif event_type == "suspicious_behavior":

        severity = random.choice([
            "high",
            "critical"
        ])

    elif event_type == "network_activity":

        severity = random.choice([
            "info",
            "warning"
        ])

    else:
        # login_success

        severity = "info"


    # --------------------------------------------------------
    # CREATE EVENT MESSAGE
    # --------------------------------------------------------

    # The message is a human-readable description
    # of what happened.

    if event_type == "login_success":

        message = "Successful user login"

    elif event_type == "login_failure":

        message = "Failed user login attempt"

    elif event_type == "network_activity":

        message = "Network activity detected"

    elif event_type == "server_error":

        message = "Server error detected"

    else:
        # suspicious_behavior

        message = "Suspicious behavior detected"


    # --------------------------------------------------------
    # GENERATE UTC TIMESTAMP
    # --------------------------------------------------------

    # The PDF requires timestamps to use
    # ISO-8601 UTC format.
    #
    # Example:
    # 2026-08-10T18:00:00Z

    timestamp = (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


    # --------------------------------------------------------
    # CREATE THE SECURITY EVENT
    # --------------------------------------------------------

    # IMPORTANT:
    #
    # These are the EXACT 9 required event properties
    # defined in the project PDF.
    #
    # No username
    # No source_ip
    # No destination_ip
    # No protocol
    # No action
    # No status
    #
    # Those properties were removed because they are
    # not part of the defined event schema.

    event = {
        "event_id": f"EVT-{event_counter:06d}",
        "timestamp": timestamp,
        "event_type": event_type,
        "severity": severity,
        "source": source,
        "user_id": user_id,
        "ip_address": ip_address,
        "device_id": device_id,
        "message": message
    }


    # --------------------------------------------------------
    # SEND EVENT TO KAFKA
    # --------------------------------------------------------

    # Send the complete security event to the
    # security-events Kafka topic.

    producer.send(topic, event)


    # Display the generated event.

    print("Sent:", event)


    # --------------------------------------------------------
    # INCREASE EVENT ID
    # --------------------------------------------------------

    # Move to the next ID for the next security event.

    event_counter += 1


    # --------------------------------------------------------
    # WAIT BEFORE CREATING THE NEXT EVENT
    # --------------------------------------------------------

    # Wait one second before generating another event.
    #
    # This simulates events arriving continuously.

    time.sleep(1)