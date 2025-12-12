# Logging Standards & Architecture

This document defines the logging levels, their semantic meaning, and the exposure logic used within the application. Strict adherence to these standards ensures logs remain readable, relevant, and performant.

## 1. The Exposure Hierarchy

Our logging architecture follows an **Additive Exposure Model**. When a specific log level is configured for the environment, the system exposes that level **and all levels of higher severity**.

| Level | Severity Weight | Exposure Logic |
| :--- | :--- | :--- |
| **CORE** | 50 (Max) | **Always Exposed.** Cannot be suppressed. |
| **ERROR** | 40 | Exposed when config is $\le$ Error |
| **WARNING** | 30 | Exposed when config is $\le$ Warning |
| **INFO** | 20 | Exposed when config is $\le$ Info |
| **TRACE** | 10 (Min) | Exposed when config is $\le$ Trace |

---

## 2. Level Definitions & Usage Guidelines

### 🔴 CORE (Level 50)
**Definition:** The heartbeat of the application. These events represent critical lifecycle milestones, security audits, or "panic" states that must be visible regardless of environment configuration.
* **Exposure:** **ALWAYS**. Even if logging is turned "off", Core messages persist.
* **When to use:**
    * Application startup and shutdown sequences.
    * Successful deployment/version reporting.
    * Critical security audits (e.g., "Admin user deleted production table").
    * Unrecoverable system crashes.
    * All  log details that define the  format of the log message(log header, results and any information most be included for the results to be valid).

### 🟠 ERROR (Level 40)
**Definition:** Failure of a specific operation or request. The application continues running, but a specific functionality has failed and user intervention or engineering attention is required.
* **When to use:**
    * Exceptions that stop a request (HTTP 500s).
    * Database connection timeouts.
    * File write permission errors.
    * External API failures.

### 🟡 WARNING (Level 30)
**Definition:** An unexpected event occurred, but the application recovered or handled it gracefully. It indicates a potential problem or a "smell" that should be monitored.
* **When to use:**
    * Usage of deprecated APIs.
    * Retrying a failed network request.
    * Configuration values missing (falling back to defaults).
    * Resource usage approaching limits (e.g., "Memory at 85%").

### 🔵 INFO (Level 20)
**Definition:** The standard operational narrative. Confirms that the application is working as expected. These logs should be purely informational and not indicate faults.
* **When to use:**
    * "User logged in successfully."
    * "Report generation job started."
    * "Service connected to database."
    * State changes (e.g., "Order status updated to Shipped").

### ⚪ TRACE (Level 1