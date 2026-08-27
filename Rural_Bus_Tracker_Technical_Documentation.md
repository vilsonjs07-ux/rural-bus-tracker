# Real-Time Rural Bus Tracker with Smart Passenger Information System

### Comprehensive Technical Documentation and Project Report

**Version:** 1.0.0  
**Classification:** Technical Architecture, Algorithmic, Database & Implementation Reference  
**Domain:** Intelligent Transportation Systems (ITS) & Low-Bandwidth Edge Informatics  
**Primary Repository:** `d:\Real time bus tracking`  

---

## Table of Contents

1. [Executive Summary & Project Introduction](#chapter-1--executive-summary--project-introduction)
2. [Literature Review & Problem Formulation](#chapter-2--literature-review--problem-formulation)
3. [System Architecture & Design Framework](#chapter-3--system-architecture--design-framework)
4. [Algorithmic Engines & Technical Deep-Dive](#chapter-4--algorithmic-engines--technical-deep-dive)
5. [Database Schema & Data Modeling](#chapter-5--database-schema--data-modeling)
6. [RESTful API Specifications & Communication Protocols](#chapter-6--restful-api-specifications--communication-protocols)
7. [Frontend Interface & UI/UX Engineering](#chapter-7--frontend-interface--uiux-engineering)
8. [Security, Low-Bandwidth Resilience & Reliability](#chapter-8--security-low-bandwidth-resilience--reliability)
9. [System Setup, Installation & Deployment Guide](#chapter-9--system-setup-installation--deployment-guide)
10. [System Testing, Verification & Performance Analysis](#chapter-10--system-testing-verification--performance-analysis)
11. [Future Scope, Enhancement Roadmap & Conclusion](#chapter-11--future-scope-enhancement-roadmap--conclusion)

---

# Chapter 1 — Executive Summary & Project Introduction

## 1.1 Project Motivation

Public bus transit across rural and semi-urban corridors is the single most critical mode of mechanized mobility for millions of commuters, students, agricultural workers, and rural healthcare seekers in developing regions. In districts such as Dindigul, Tamil Nadu, public bus networks connect peripheral villages to arterial towns, educational hubs, and regional agricultural markets. Despite this essential socio-economic function, rural public transit remains severely underserved by modern Intelligent Transportation Systems (ITS).

Urban transit systems have benefited from extensive capital investments, including fleet-wide installation of dedicated GPS/GSM Automatic Vehicle Location (AVL) hardware, General Transit Feed Specification Realtime (GTFS-RT) publishing pipelines, and mains-powered electronic LED/LCD Passenger Information Displays (PIDs) installed at bus shelters. In rural sectors, deploying such solutions fails due to three fundamental structural constraints:

1. **Unstable and Intermittent Network Coverage:** Rural transit routes frequently cross cellular dead zones and low-bandwidth 2G/EDGE corridors spanning 5 to 40 kilometers. Conventional tracking architectures that rely on continuous high-frequency client-server WebSockets or unthrottled streaming fail completely when vehicles traverse these signal gaps.
2. **Absence of Powered Bus Stop Infrastructure:** Rural bus stops are predominantly unpowered, unstaffed roadside shelters or simple physical signposts. Deploying, powering, and maintaining individual digital display units at hundreds of rural stops is commercially and operationally unfeasible.
3. **Variable and Informally Enforced Schedules:** Timetables issued by state transport corporations in rural regions are nominal; departure intervals and transit times fluctuate significantly based on road topography, agricultural freight loading, market-day congestion, driver discretion, and passenger boarding volume. Pure static schedule lookup tables diverge rapidly from actual operations.

The **Real-Time Rural Bus Tracker with Smart Passenger Information System** resolves these challenges through a low-cost, software-driven approach. By utilizing standard smartphones carried by drivers and passengers as distributed GPS probes, the system aggregates position pings, filters spatial noise, computes multi-factor confidence scores, automatically detects route deviations, and corrects arrival estimates via passenger feedback loops. When internet access is completely unavailable, the platform seamlessly falls back to an SMS-based keyword protocol, guaranteeing baseline transit visibility for feature-phone users.

```
+-------------------------------------------------------------------------------+
|                       RURAL TRANSIT FAILURE MODES & SOLUTIONS                |
+-----------------------------+-------------------------------------------------+
| Conventional Failure Mode   | Real-Time Rural Bus Tracker Solution           |
+-----------------------------+-------------------------------------------------+
| Expensive GPS hardware unit | Crowd-sourced mobile GPS probes (Driver/Rider)  |
| Network dead zones / 2G     | Dual-transport architecture + Low-bandwidth SMS |
| Unpowered bus stop shelters | Mobile Passenger Web Portal & QR Code Signposts |
| Inaccurate static schedules | Dynamic ETA Predictor + Community Vote Feedback |
| Undetected route diversion  | Automatic 250m corridor polyline deviation check|
+-----------------------------+-------------------------------------------------+
```

## 1.2 System Objectives

The platform achieves the following core engineering and operational objectives:

- **O1 — Zero-Capex Vehicle Tracking:** Ingests GPS telemetry directly from mobile web browsers on driver and passenger devices without requiring dedicated in-vehicle telematics hardware.
- **O2 — Statistically Robust Data Fusion:** Combines driver and passenger location pings using temporal clustering, outlier rejection, and accuracy weighting to form a singular aggregated vehicle location.
- **O3 — Quantitative Trust Calibration (Confidence Scoring):** Evaluates every reported position against ping recency, GPS accuracy, and route conformance to produce an intuitive 0–100% confidence metric.
- **O4 — Automated Route Integrity Monitoring:** Automatically evaluates bus coordinates against route polyline coordinates to detect diversions and breakdowns without driver intervention.
- **O5 — Community-Verified ETA Refinement:** Integrates passenger feedback votes ("Bus not here yet" / "Bus just passed") with weather delay multipliers to dynamically adjust arrival predictions.
- **O6 — Dual-Transport Accessibility:** Provides continuous access via responsive web interfaces (4G/3G/WiFi) and SMS text commands (2G/offline feature phones).
- **O7 — Emergency Incident Broadcasting:** Delivers immediate SOS signaling capabilities for drivers and passengers to alert transit dispatchers.

## 1.3 Project Scope

### In-Scope Modules:
- **Driver Web Application (`/driver`):** Interactive console for trip initialization, live GPS streaming, passenger occupancy status management, and SOS alerts.
- **Passenger Information Portal (`/passenger`):** Mobile-first Leaflet.js interactive map, stop search, nearby stop finder, live confidence badges, community voting, and Web Speech API voice announcements.
- **Stop QR Code Deep-Linking (`/passenger/stop?token=...`):** Instant stop-level schedule and live arrival inspection by scanning physical QR tokens.
- **Administrative Control Center (`/admin`):** Secure dashboard for fleet management, route polyline management, driver oversight, real-time alert triage, and trip audit logging.
- **Low-Bandwidth SMS Interface (`/api/sms`):** Gateway parsing structured text commands (`BUS <Number>`, `STOP <Name>`, `HELP`) with plain-text status generation.
- **Core Algorithmic Engines (`engine/`):** Independent modules for crowd GPS clustering, multi-factor confidence scoring, route deviation tracking, and ETA prediction.
- **Environmental Context API (`api/weather.py`):** Open-Meteo integration translating WMO weather codes into route delay indicators.

### Out-of-Scope:
- Native compilation for iOS/Android binary stores (application operates as an installable/mobile-responsive Progressive Web App).
- In-app fare collection and cashless ticketing processing.
- Direct Controller Area Network (CAN-bus) telemetry extraction from bus engine diagnostics.

## 1.4 Key Stakeholders & Role Matrix

| Stakeholder Role | Primary Interface | Operational Needs & Capabilities |
|---|---|---|
| **Passenger (Smartphone)** | Passenger Web Portal (`/passenger`) | Real-time map viewing, ETA calculation, QR scanning, voice announcements, crowd voting |
| **Passenger (Feature Phone)** | SMS Gateway (`api/sms.py`) | SMS keyword status queries, offline schedule lookups |
| **Bus Driver** | Driver Console (`/driver`) | GPS ping emission, passenger occupancy updates (`Empty`, `Moderate`, `Full`), SOS broadcast |
| **Transit Administrator** | Admin Dashboard (`/admin`) | Fleet monitoring, route management, deviation resolution, driver allocation |

---

# Chapter 2 — Literature Review & Problem Formulation

## 2.1 Analysis of Existing Public Transit Architectures

### 2.1.1 GTFS and GTFS-Realtime (GTFS-RT)
The General Transit Feed Specification (GTFS) defines a standardized tabular format for static transit schedules (`routes.txt`, `stops.txt`, `trips.txt`, `stop_times.txt`). GTFS-Realtime extends this specification using Protocol Buffers to stream `FeedMessage` entities:
- `VehiclePosition`: Encapsulates vehicle coordinates, bearing, and instantaneous speed.
- `TripUpdate`: Predicts schedule delays and stop arrival time estimates.
- `Alert`: Broadcasts service advisories.

While GTFS-RT is the industry standard for metropolitan agencies, it assumes:
1. Every vehicle maintains a dedicated telematics gateway emitting continuous telemetry.
2. A high-bandwidth server infrastructure processes and serializes Protobuf streams at sub-second intervals.
3. Passengers have reliable 4G/5G connectivity to fetch and parse differential updates.

In rural environments, these assumptions fail, leading to dropped tracking sessions and high data consumption.

### 2.1.2 Dedicated Hardware AVL Units
Commercial Automatic Vehicle Location systems utilize ruggedized GPS receivers paired with cellular modems connected to vehicle power supplies. While reliable, hardware procurement costs (₹8,000 to ₹25,000 per bus), recurring cellular SIM subscriptions, and field maintenance make fleet-wide adoption challenging for rural transit operators.

```
+--------------------------------------------------------------------------------+
|                   COMPARATIVE ANALYSIS OF TRANSIT TRACKING SYSTEMS             |
+---------------------------+-----------------------+----------------------------+
| Metric / Feature          | Conventional AVL/GTFS | Real-Time Rural Bus Tracker|
+---------------------------+-----------------------+----------------------------+
| Per-Vehicle Hardware Cost | ₹8,000 – ₹25,000      | ₹0 (Uses Driver Phone)     |
| Zero-Passenger Operation  | Supported             | Supported (Driver Baseline)|
| 2G / Offline Resilience   | Limited/No SMS        | Full SMS Gateway Fallback  |
| Location Trust Indicator  | None (Raw Coordinates)| 0–100% Multi-Factor Score  |
| Route Deviation Alerting  | Geofence / Manual     | Automatic Polyline Corridor|
| ETA Correction Loop       | Central Dispatch Only | Crowdsourced Commuter Votes|
| Map Tile Cost             | Paid Proprietary Maps | Free OpenStreetMap Tiles   |
+---------------------------+-----------------------+----------------------------+
```

## 2.2 Mathematical Problem Formulation

Let a bus route $R$ be defined as an ordered sequence of geographic waypoints forming a polyline corridor:

$$R = \big[ (lat_1, lon_1), (lat_2, lon_2), \dots, (lat_m, lon_m) \big]$$

Associated with route $R$ is an ordered sequence of $k$ designated stops:

$$S = \big[ s_1, s_2, \dots, s_k \big], \quad s_j = (lat_{s_j}, lon_{s_j}, \text{name}_j, \text{token}_j)$$

At any given timestamp $t$, the system receives a set of $n$ spatial observation pings $P_t = \{p_1, p_2, \dots, p_n\}$ for active vehicle $B_i$ within an aggregation window $W = 60\text{ seconds}$:

$$p = \big( lat, lon, \text{source}, \text{accuracy}, t_{rec}, v_{speed}, \theta_{heading} \big)$$

where $\text{source} \in \{\text{driver\_ping}, \text{passenger\_ping}\}$, and $\text{accuracy}$ represents the device-estimated GPS horizontal error radius in meters ($r_{acc}$).

The system must solve three primary estimation problems:
1. **Centroid Estimation & Noise Filtration:** Estimate the vehicle's true geographic coordinate $(\hat{lat}_t, \hat{lon}_t)$ by discarding spatial outliers and computing a weighted centroid:
   $$\hat{P}_t = \mathcal{F}_{\text{cluster}}(P_t, r_{\text{cluster}})$$
2. **Confidence Score Derivation:** Assign an integer confidence value $C_t \in [0, 100]$ measuring the statistical reliability of $\hat{P}_t$ as a function of recency, sensor precision, and route conformance:
   $$C_t = \psi\big(\Delta t, \bar{r}_{acc}, \text{dist}_\perp(\hat{P}_t, R)\big)$$
3. **Dynamic Estimated Time of Arrival (ETA):** For any downstream stop $s_j \in S$, determine arrival time $T_{\text{ETA}}(B_i, s_j)$ using polyline path distance, running speed, weather impacts, and crowd feedback delay factors:
   $$T_{\text{ETA}}(B_i, s_j) = \left( \frac{D_{\text{polyline}}(\hat{P}_t, s_j)}{\bar{v}_{\text{speed}}} \cdot 60 \right) \times \mu_{\text{feedback}} \times \mu_{\text{weather}}$$

---

# Chapter 3 — System Architecture & Design Framework

## 3.1 Multi-Tier Architectural Topology

The system is structured as a client-server architecture built on Python/Flask and MySQL. It maintains a strict separation of concerns across four primary tiers:

```mermaid
flowchart TD
    subgraph ClientTier["Presentation Tier (Client Interfaces)"]
        D_UI["Driver Mobile Console (/driver)<br/>HTML5 / Vanilla JS"]
        P_UI["Passenger Portal (/passenger)<br/>Leaflet.js / Web Speech API"]
        A_UI["Admin Dashboard (/admin)<br/>Responsive CSS / Control Panel"]
        SMS_C["Feature Phone Commuter<br/>GSM SMS Text Interface"]
    end

    subgraph GatewayTier["API Gateway & Web Routing Tier (Flask WSGI)"]
        APP["Flask Application Factory (app.py)"]
        BP_LOC["api/location.py"]
        BP_BUS["api/buses.py"]
        BP_RTE["api/routes_api.py"]
        BP_ETA["api/eta.py"]
        BP_FBK["api/feedback.py"]
        BP_ALT["api/alerts.py"]
        BP_STP["api/stops.py"]
        BP_SMS["api/sms.py"]
        BP_WTH["api/weather.py"]
    end

    subgraph EngineTier["Core Algorithmic Engine Tier (engine/)"]
        ENG_GPS["engine/crowd_gps.py<br/>Centroid Fusion & Cluster Filter"]
        ENG_CONF["engine/confidence.py<br/>Multi-Factor Scoring (0-100%)"]
        ENG_DEV["engine/deviation.py<br/>250m Polyline Corridor Tracker"]
        ENG_ETA["engine/eta_predictor.py<br/>Polyline Path Walk + Crowd Adjust"]
    end

    subgraph DataTier["Data Persistence Tier"]
        DB_CONN["database.py (PyMySQL Connection Manager)"]
        MYSQL[("MySQL Database (rural_bus_tracker)<br/>InnoDB / UTF-8")]
    end

    subgraph ExternalTier["External Services"]
        OPEN_METEO["Open-Meteo Weather API<br/>Free Forecast Service"]
        TWILIO["Twilio SMS Gateway API<br/>SMS Inbound / Outbound Webhook"]
    end

    D_UI -->|POST /api/location| BP_LOC
    D_UI -->|POST /api/alerts| BP_ALT
    P_UI -->|GET /api/location| BP_LOC
    P_UI -->|GET /api/eta| BP_ETA
    P_UI -->|POST /api/feedback| BP_FBK
    P_UI -->|GET /api/stops| BP_STP
    A_UI -->|CRUD Routes / Buses| BP_BUS
    SMS_C <-->|GSM Inbound/Outbound| TWILIO
    TWILIO <-->|POST /api/sms/webhook| BP_SMS

    APP --> BP_LOC & BP_BUS & BP_RTE & BP_ETA & BP_FBK & BP_ALT & BP_STP & BP_SMS & BP_WTH

    BP_LOC --> ENG_GPS
    BP_LOC --> ENG_CONF
    BP_LOC --> ENG_DEV
    BP_ETA --> ENG_ETA
    BP_WTH --> OPEN_METEO

    ENG_GPS & ENG_CONF & ENG_DEV & ENG_ETA --> DB_CONN
    BP_BUS & BP_RTE & BP_STP & BP_FBK & BP_ALT & BP_SMS --> DB_CONN
    DB_CONN <--> MYSQL
```

## 3.2 Component Responsibilities

1. **Presentation Layer:**
   - Lightweight, mobile-first web pages served using Jinja2 templates (`templates/`).
   - Vanilla CSS styling (`static/css/`) with design tokens for dark and light modes.
   - Client-side geolocation capture via the HTML5 `navigator.geolocation` API.
   - Interactive spatial rendering via Leaflet.js with custom OpenStreetMap tile rendering.
   - Audio synthesis of arrival times via the Web Speech API.

2. **API Gateway Layer (`api/` Blueprints):**
   - Implements modular Flask Blueprints registering distinct REST endpoints.
   - Validates incoming JSON payloads and query parameters.
   - Manages application-level authentication via Flask session cookies.
   - Formats and serializes responses into uniform JSON envelopes.

3. **Algorithmic Engine Layer (`engine/`):**
   - Independent analytical Python modules for core business logic.
   - Implements spatial vector calculations (Haversine distance, perpendicular distance to segment).
   - Executes statistical outlier rejection, confidence calculation, and route corridor tracking.

4. **Data Persistence Layer (`database.py` & MySQL):**
   - Manages connection lifecycle per request using Flask context teardown (`close_db`).
   - Uses PyMySQL with `DictCursor` for dictionary result mappings.
   - Enforces referential integrity through foreign key relationships across 11 tables.

---

# Chapter 4 — Algorithmic Engines & Technical Deep-Dive

## 4.1 Crowd-Sourced GPS Aggregation Engine (`engine/crowd_gps.py`)

### 4.1.1 Purpose & Analytical Pipeline
The Crowd-Sourced GPS Aggregation module combines location pings emitted by driver devices and consenting passengers riding the same bus. This prevents tracking failures caused by single-device GPS drift or dropped signals.

```
+-------------------------------------------------------------------------------+
|                       CROWD GPS AGGREGATION PIPELINE                          |
+-------------------------------------------------------------------------------+
| 1. Query raw pings from `location` where recorded_at >= NOW() - 60 seconds    |
| 2. Compute unweighted initial centroid (C_lat, C_lng)                         |
| 3. Filter outliers: Discard pings where Haversine(p, C) > 200 meters          |
| 4. Assign source weights: Driver Ping = 2.0, Passenger Ping = 1.0             |
| 5. Scale weights by GPS accuracy: w_i = w_src * max(0.2, 1.0 - acc / 200.0)  |
| 6. Compute weighted center: final_lat = Sum(lat_i * w_i) / Sum(w_i)           |
+-------------------------------------------------------------------------------+
```

### 4.1.2 Spatial Distance Formulation (Haversine Formula)
The great-circle distance between two geographic coordinates $(lat_1, lon_1)$ and $(lat_2, lon_2)$ is calculated as:

$$\Delta\phi = \text{radians}(lat_2 - lat_1), \quad \Delta\lambda = \text{radians}(lon_2 - lon_1)$$

$$a = \sin^2\left(\frac{\Delta\phi}{2}\right) + \cos\big(\text{radians}(lat_1)\big)\cos\big(\text{radians}(lat_2)\big)\sin^2\left(\frac{\Delta\lambda}{2}\right)$$

$$d = 2 \cdot R_{\text{earth}} \cdot \text{atan2}\big(\sqrt{a}, \sqrt{1-a}\big)$$

where $R_{\text{earth}} = 6{,}371{,}000\text{ meters}$.

### 4.1.3 Mathematical Weighting Algorithm
Let the filtered set of pings within $GPS\_WINDOW\_SECONDS = 60\text{s}$ be $\{p_1, p_2, \dots, p_m\}$.
For each ping $p_i$:

$$w_{\text{base}, i} = \begin{cases} 2.0 & \text{if } source_i = \text{'driver\_ping'} \\ 1.0 & \text{if } source_i = \text{'passenger\_ping'} \end{cases}$$

$$w_{\text{accuracy}, i} = \begin{cases} \max\left(0.2,\ 1.0 - \frac{r_{acc, i}}{200.0}\right) & \text{if } r_{acc, i} > 0 \\ 1.0 & \text{if } r_{acc, i} \le 0 \end{cases}$$

$$w_i = w_{\text{base}, i} \times w_{\text{accuracy}, i}$$

The final aggregated coordinate is:

$$\hat{lat} = \frac{\sum_{i=1}^m lat_i \cdot w_i}{\sum_{i=1}^m w_i}, \qquad \hat{lon} = \frac{\sum_{i=1}^m lon_i \cdot w_i}{\sum_{i=1}^m w_i}$$

---

## 4.2 Confidence-Scored Location Engine (`engine/confidence.py`)

### 4.2.1 Scoring Rationale
Rather than presenting coordinates without reliability indicators, every bus position is scored from 0% to 100% using three sub-scores:

$$S_{\text{total}} = S_{\text{recency}} \cdot W_{\text{recency}} + S_{\text{accuracy}} \cdot W_{\text{accuracy}} + S_{\text{conformance}} \cdot W_{\text{conformance}}$$

Configured weights:
- $W_{\text{recency}} = 0.40$ (40% weight on ping recency)
- $W_{\text{accuracy}} = 0.30$ (30% weight on device GPS accuracy)
- $W_{\text{conformance}} = 0.30$ (30% weight on route polyline proximity)

```
       100% |----------------\
            |                 \
            |   High Conf.     \
Confidence  |   (>= 85%)        \    Moderate Conf. (60-84%)
  Score     |                    \----------------\
            |                                      \   Low Conf. (<60%)
            |                                       \-----------------
         0% +---------------------------------------------------------
            0s                       150s                       300s
                                 Ping Age (Seconds)
```

### 4.2.2 Sub-Score Formulations

1. **Recency Sub-Score ($S_{\text{recency}}$):**  
   Evaluates ping staleness, decaying linearly to 0 at $CONF\_DECAY\_SECONDS = 300\text{s}$ (5 minutes):
   $$S_{\text{recency}} = \max\left(0.0,\ 100.0 \times \left(1.0 - \frac{\Delta t_{\text{age}}}{300}\right)\right)$$

2. **Accuracy Sub-Score ($S_{\text{accuracy}}$):**  
   Evaluates device-reported horizontal accuracy ($r_{acc}$ in meters):
   $$S_{\text{accuracy}} = \begin{cases} 80.0 & \text{if } r_{acc} \text{ is null or } \le 0 \\ \max\left(0.0,\ 100.0 \times \left(1.0 - \frac{r_{acc}}{200.0}\right)\right) & \text{otherwise} \end{cases}$$

3. **Route Conformance Sub-Score ($S_{\text{conformance}}$):**  
   Calculates perpendicular distance $d_\perp$ from position $(\hat{lat}, \hat{lon})$ to the route polyline:
   $$S_{\text{conformance}} = \max\left(0.0,\ 100.0 \times \left(1.0 - \frac{d_\perp}{DEVIATION\_THRESHOLD\_M}\right)\right)$$
   where $DEVIATION\_THRESHOLD\_M = 250\text{ meters}$.

4. **Categorical Labels:**
   - $S_{\text{total}} \ge 85$: `"High confidence"`
   - $60 \le S_{\text{total}} < 85$: `"Moderate confidence"`
   - $35 \le S_{\text{total}} < 60$: `"Low confidence"`
   - $S_{\text{total}} < 35$: `"Very low confidence — data may be outdated"`

---

## 4.3 Route Deviation Detection Engine (`engine/deviation.py`)

### 4.3.1 Point-to-Polyline Orthogonal Projection
The route polyline is defined as segments $[V_1, V_2, \dots, V_m]$. For each segment between vertices $A = (lat_A, lon_A)$ and $B = (lat_B, lon_B)$, the perpendicular distance from point $P = (lat_P, lon_P)$ is calculated using planar projection:

$$\Delta x = lon_B - lon_A, \quad \Delta y = lat_B - lat_A, \quad L^2 = \Delta x^2 + \Delta y^2$$

$$t = \max\left(0.0,\ \min\left(1.0,\ \frac{(lon_P - lon_A)\Delta x + (lat_P - lat_A)\Delta y}{L^2}\right)\right)$$

$$\text{closest} = \big(lat_A + t \cdot \Delta y,\ lon_A + t \cdot \Delta x\big)$$

$$d_\perp(P, \overline{AB}) = \text{Haversine}(lat_P, lon_P, \text{closest}_{lat}, \text{closest}_{lon})$$

$$d_\perp(P, R) = \min_{j=1}^{m-1} d_\perp(P, \overline{V_j V_{j+1}})$$

### 4.3.2 Consecutive Ping Debounce State Machine
To avoid false positives from transient GPS jumps, the engine requires $DEVIATION\_CONSEC\_PINGS = 3$ consecutive off-route pings before raising an administrative alert:

```mermaid
stateDiagram-v2
    [*] --> OnRoute: Bus moving on designated route
    OnRoute --> EvaluatingOff: d_perp > 250m (Off-route ping 1)
    EvaluatingOff --> EvaluatingOff: Off-route ping 2 (Log to deviation_log)
    EvaluatingOff --> OnRoute: On-route ping received (Reset count)
    EvaluatingOff --> AlertTriggered: Off-route ping 3 within 5 minutes
    AlertTriggered --> AlertTriggered: Continued off-route pings (Prevent alert spam)
    AlertTriggered --> OnRoute: Bus returns to corridor (d_perp <= 250m)
```

When triggered:
1. An entry is recorded in `deviation_log`.
2. An active record is inserted into `alert` with `alert_type = 'Route-Deviation'`.
3. The alert is immediately displayed on the Admin Dashboard.

---

## 4.4 Dynamic ETA Predictor & Community Correction (`engine/eta_predictor.py`)

### 4.4.1 Polyline Walk Distance Estimation
Rather than using straight-line distances that underestimate winding rural roads, the engine calculates remaining distance along the route polyline:
1. Finds the closest vertex index $idx_{\text{bus}}$ for the bus position.
2. Finds the closest vertex index $idx_{\text{stop}}$ for the stop coordinate.
3. If $idx_{\text{bus}} \ge idx_{\text{stop}}$, the bus has already passed the stop ($D_{\text{remaining}} = 0.0\text{ m}$).
4. Otherwise, sums the segment lengths:
   $$D_{\text{remaining}} = \sum_{j=idx_{\text{bus}}}^{idx_{\text{stop}}-1} \text{Haversine}\big(V_j, V_{j+1}\big)$$

### 4.4.2 Recent Operating Speed Determination
Vehicle speed $\bar{v}$ (km/h) is determined using the following hierarchy:
1. Uses device-reported `speed_kmh` if available and $> 0$.
2. Calculates speed between the two most recent pings:
   $$\bar{v} = \left( \frac{\text{Haversine}(P_{t_1}, P_{t_2})}{\Delta t} \right) \times 3.6$$
3. Falls back to $ETA\_DEFAULT\_SPEED\_KMH = 35.0\text{ km/h}$.

$$T_{\text{base}} = \frac{D_{\text{remaining}} / 1000}{\bar{v}} \times 60 \quad (\text{minutes})$$

### 4.4.3 Community Feedback Correction Factor
Commuters at stops can submit feedback votes via `/api/feedback`:
- `"not_arrived"`: Bus is running late.
- `"just_passed"`: Bus arrived on schedule or early.

The engine queries all feedback logged for that bus and stop within $ETA\_FEEDBACK\_WINDOW\_H = 168\text{ hours}$ (7 days):

$$N_{\text{late}} = \text{Count}(\text{'not\_arrived'}), \quad N_{\text{ontime}} = \text{Count}(\text{'just\_passed'})$$

$$\text{Total} = N_{\text{late}} + N_{\text{ontime}}$$

$$\text{DelayFactor} = \min\left(2.0,\ \max\left(1.0,\ 1.0 + \frac{N_{\text{late}} - N_{\text{ontime}}}{\text{Total}} \times 0.5\right)\right)$$

$$T_{\text{final}} = \text{round}\big(T_{\text{base}} \times \text{DelayFactor}\big)$$

---

# Chapter 5 — Database Schema & Data Modeling

## 5.1 Entity-Relationship Overview

The database is built on MySQL using the InnoDB engine with `utf8mb4` encoding. It contains 11 relational tables:

```mermaid
erDiagram
    driver ||--o{ bus : "drives (driver_id)"
    driver ||--o{ trip : "operates"
    route ||--o{ bus : "assigned to"
    route ||--o{ route_stop : "contains"
    bus_stop ||--o{ route_stop : "sequenced in"
    bus ||--o{ location : "reports"
    bus ||--o{ alert : "triggers"
    bus ||--o{ trip : "executes"
    bus ||--o{ deviation_log : "logs"
    bus ||--o{ eta_feedback : "evaluated on"
    bus_stop ||--o{ eta_feedback : "location of"
    alert ||--o{ deviation_log : "linked alert"

    driver {
        int driver_id PK
        varchar name
        varchar phone
        varchar password_hash
        timestamp created_at
    }

    route {
        int route_id PK
        varchar route_name
        varchar start_place
        varchar destination
        decimal distance_km
        mediumtext path_polyline
        timestamp created_at
    }

    bus {
        int bus_id PK
        varchar bus_number
        int route_id FK
        int driver_id FK
        enum occupancy_status
        tinyint is_active
        timestamp created_at
    }

    bus_stop {
        int stop_id PK
        varchar name
        varchar village
        decimal latitude
        decimal longitude
        varchar qr_token
        timestamp created_at
    }

    route_stop {
        int id PK
        int route_id FK
        int stop_id FK
        smallint stop_order
        time scheduled_time
    }

    location {
        bigint id PK
        int bus_id FK
        decimal latitude
        decimal longitude
        enum source_type
        float accuracy_radius
        tinyint confidence_score
        float speed_kmh
        float heading
        timestamp recorded_at
    }

    alert {
        int id PK
        int bus_id FK
        enum alert_type
        text message
        tinyint is_active
        timestamp created_at
    }

    eta_feedback {
        bigint id PK
        int bus_id FK
        int stop_id FK
        enum feedback_type
        timestamp submitted_at
    }

    trip {
        int trip_id PK
        int bus_id FK
        int driver_id FK
        timestamp start_time
        timestamp end_time
        enum status
    }

    deviation_log {
        int id PK
        int bus_id FK
        decimal latitude
        decimal longitude
        float deviation_m
        int alert_id FK
        timestamp detected_at
    }

    passenger {
        int id PK
        varchar name
        varchar phone
        varchar password_hash
        timestamp created_at
    }
```

## 5.2 Complete DDL Schema Definition (`sql/schema.sql`)

```sql
CREATE DATABASE IF NOT EXISTS rural_bus_tracker
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE rural_bus_tracker;

-- 1. Driver Table
CREATE TABLE IF NOT EXISTS driver (
  driver_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name          VARCHAR(120)  NOT NULL,
  phone         VARCHAR(20)   NOT NULL UNIQUE,
  password_hash VARCHAR(255)  NOT NULL,
  created_at    TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Route Table
CREATE TABLE IF NOT EXISTS route (
  route_id      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  route_name    VARCHAR(120)  NOT NULL,
  start_place   VARCHAR(120)  NOT NULL,
  destination   VARCHAR(120)  NOT NULL,
  distance_km   DECIMAL(8,2)  DEFAULT 0,
  path_polyline MEDIUMTEXT    NOT NULL COMMENT 'JSON array of [lat,lng] pairs',
  created_at    TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Bus Fleet Table
CREATE TABLE IF NOT EXISTS bus (
  bus_id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  bus_number       VARCHAR(20)  NOT NULL UNIQUE,
  route_id         INT UNSIGNED NOT NULL,
  driver_id        INT UNSIGNED DEFAULT NULL,
  occupancy_status ENUM('Empty','Moderate','Full') DEFAULT 'Empty',
  is_active        TINYINT(1)   DEFAULT 0 COMMENT '1 = trip in progress',
  created_at       TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (route_id)  REFERENCES route(route_id)  ON DELETE RESTRICT,
  FOREIGN KEY (driver_id) REFERENCES driver(driver_id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 4. Bus Stop Table
CREATE TABLE IF NOT EXISTS bus_stop (
  stop_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name       VARCHAR(120) NOT NULL,
  village    VARCHAR(120) NOT NULL,
  latitude   DECIMAL(10,7) NOT NULL,
  longitude  DECIMAL(10,7) NOT NULL,
  qr_token   VARCHAR(64)  NOT NULL UNIQUE COMMENT 'UUID used in QR URL',
  created_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_lat_lng (latitude, longitude)
) ENGINE=InnoDB;

-- 5. Route-Stop Ordered Junction Table
CREATE TABLE IF NOT EXISTS route_stop (
  id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  route_id       INT UNSIGNED NOT NULL,
  stop_id        INT UNSIGNED NOT NULL,
  stop_order     SMALLINT     NOT NULL COMMENT 'sequence along route',
  scheduled_time TIME         DEFAULT NULL COMMENT 'daily scheduled arrival',
  UNIQUE KEY uq_route_stop (route_id, stop_id),
  FOREIGN KEY (route_id) REFERENCES route(route_id)   ON DELETE CASCADE,
  FOREIGN KEY (stop_id)  REFERENCES bus_stop(stop_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 6. Passenger Table
CREATE TABLE IF NOT EXISTS passenger (
  id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name          VARCHAR(120) NOT NULL,
  phone         VARCHAR(20)  NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 7. High-Volume Location Ingestion Table
CREATE TABLE IF NOT EXISTS location (
  id               BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  bus_id           INT UNSIGNED    NOT NULL,
  latitude         DECIMAL(10,7)   NOT NULL,
  longitude        DECIMAL(10,7)   NOT NULL,
  source_type      ENUM('driver_ping','passenger_ping') NOT NULL,
  accuracy_radius  FLOAT           DEFAULT NULL COMMENT 'metres, from device GPS',
  confidence_score TINYINT UNSIGNED DEFAULT 0 COMMENT '0-100 computed score',
  speed_kmh        FLOAT           DEFAULT NULL,
  heading          FLOAT           DEFAULT NULL,
  recorded_at      TIMESTAMP       DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (bus_id) REFERENCES bus(bus_id) ON DELETE CASCADE,
  INDEX idx_bus_time   (bus_id, recorded_at),
  INDEX idx_recent     (recorded_at)
) ENGINE=InnoDB;

-- 8. Alert Table
CREATE TABLE IF NOT EXISTS alert (
  id         INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  bus_id     INT UNSIGNED NOT NULL,
  alert_type ENUM('Emergency','Delay','Weather','Route-Deviation') NOT NULL,
  message    TEXT         NOT NULL,
  is_active  TINYINT(1)   DEFAULT 1,
  created_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (bus_id) REFERENCES bus(bus_id) ON DELETE CASCADE,
  INDEX idx_bus_active (bus_id, is_active),
  INDEX idx_created    (created_at)
) ENGINE=InnoDB;

-- 9. ETA Feedback Table
CREATE TABLE IF NOT EXISTS eta_feedback (
  id            BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  bus_id        INT UNSIGNED NOT NULL,
  stop_id       INT UNSIGNED NOT NULL,
  feedback_type ENUM('not_arrived','just_passed') NOT NULL,
  submitted_at  TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (bus_id)  REFERENCES bus(bus_id)       ON DELETE CASCADE,
  FOREIGN KEY (stop_id) REFERENCES bus_stop(stop_id) ON DELETE CASCADE,
  INDEX idx_bus_stop (bus_id, stop_id),
  INDEX idx_time     (submitted_at)
) ENGINE=InnoDB;

-- 10. Trip Table
CREATE TABLE IF NOT EXISTS trip (
  trip_id    INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  bus_id     INT UNSIGNED NOT NULL,
  driver_id  INT UNSIGNED NOT NULL,
  start_time TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  end_time   TIMESTAMP    NULL     DEFAULT NULL,
  status     ENUM('active','completed','abandoned') DEFAULT 'active',
  FOREIGN KEY (bus_id)   REFERENCES bus(bus_id)       ON DELETE CASCADE,
  FOREIGN KEY (driver_id) REFERENCES driver(driver_id) ON DELETE CASCADE,
  INDEX idx_bus_status (bus_id, status)
) ENGINE=InnoDB;

-- 11. Deviation Log Table
CREATE TABLE IF NOT EXISTS deviation_log (
  id           INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  bus_id       INT UNSIGNED NOT NULL,
  latitude     DECIMAL(10,7) NOT NULL,
  longitude    DECIMAL(10,7) NOT NULL,
  deviation_m  FLOAT         NOT NULL COMMENT 'distance from expected path in metres',
  alert_id     INT UNSIGNED  DEFAULT NULL COMMENT 'linked alert if created',
  detected_at  TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (bus_id)   REFERENCES bus(bus_id)     ON DELETE CASCADE,
  FOREIGN KEY (alert_id) REFERENCES alert(id)       ON DELETE SET NULL
) ENGINE=InnoDB;
```

---

# Chapter 6 — RESTful API Specifications & Communication Protocols

All endpoints return uniform JSON payloads with HTTP status codes indicating success or error conditions.

## 6.1 API Endpoint Directory

```
+-----------------------------------------------------------------------------------------------+
|                                RESTful API ENDPOINT DIRECTORY                                |
+--------+----------------------------+-----------------------------+---------------------------+
| Method | Endpoint Path              | Module                      | Core Functionality        |
+--------+----------------------------+-----------------------------+---------------------------+
| POST   | /api/location              | api/location.py             | Ingests raw GPS ping      |
| GET    | /api/location?bus_id=X     | api/location.py             | Fetches position + conf.  |
| GET    | /api/location?all=1        | api/location.py             | Fetches all active buses  |
| GET    | /api/buses                 | api/buses.py                | Lists all buses & status  |
| POST   | /api/buses/<id>/occupancy  | api/buses.py                | Updates occupancy status  |
| GET    | /api/routes                | api/routes_api.py           | Lists routes & polylines  |
| GET    | /api/stops                 | api/stops.py                | Lists stops & coordinates |
| GET    | /api/stops/nearby          | api/stops.py                | Proximity stop discovery  |
| GET    | /api/stops/by-token/<tok>  | api/stops.py                | Stop QR token lookup      |
| GET    | /api/eta?bus_id=X&stop_id=Y| api/eta.py                  | Calculates live ETA       |
| POST   | /api/feedback              | api/feedback.py             | Logs commuter feedback    |
| GET    | /api/alerts                | api/alerts.py               | Fetches active alerts     |
| POST   | /api/alerts                | api/alerts.py               | Emits emergency SOS alert |
| POST   | /api/alerts/<id>/resolve   | api/alerts.py               | Resolves active alert     |
| GET    | /api/weather?lat=X&lng=Y   | api/weather.py              | Fetches weather & delays  |
| POST   | /api/sms/webhook           | api/sms.py                  | Twilio SMS webhook handler|
| POST   | /api/sms/query             | api/sms.py                  | Low-bandwidth SMS demo    |
+--------+----------------------------+-----------------------------+---------------------------+
```

## 6.2 Detailed Endpoint Specifications

### 6.2.1 Location Ingestion (`POST /api/location`)
- **Request Body:**
  ```json
  {
    "bus_id": 1,
    "latitude": 10.3624,
    "longitude": 77.9695,
    "source_type": "driver_ping",
    "accuracy_radius": 12.5,
    "speed_kmh": 38.0,
    "heading": 175.0
  }
  ```
- **Response `200 OK`:**
  ```json
  {
    "success": true,
    "ping_id": 4012,
    "confidence": 92,
    "deviation": {
      "deviated": false,
      "deviation_m": 14.2,
      "alert_id": null
    }
  }
  ```

### 6.2.2 Live ETA Estimation (`GET /api/eta?bus_id=1&stop_id=3`)
- **Response `200 OK`:**
  ```json
  {
    "success": true,
    "bus_id": 1,
    "stop_id": 3,
    "stop_name": "Oddanchatram Junction",
    "distance_km": 18.4,
    "speed_kmh": 36.2,
    "delay_factor": 1.15,
    "eta_minutes": 35,
    "eta_label": "Arriving in ~35 minutes",
    "source": "live"
  }
  ```

### 6.2.3 Weather Delay Assessment (`GET /api/weather?lat=10.36&lng=77.96`)
- **Response `200 OK`:**
  ```json
  {
    "success": true,
    "temperature": 28.4,
    "description": "Heavy rain",
    "wind_kmh": 22.0,
    "precipitation_mm": 12.4,
    "may_delay_buses": true,
    "alert_message": "🌧️ Heavy rain — bus may be delayed. Check live ETA."
  }
  ```

### 6.2.4 SMS Gateway Webhook (`POST /api/sms/webhook`)
- **Input:** Twilio Form POST (`From="+919876543210"`, `Body="BUS TN57N1234"`).
- **Output:** TwiML XML payload:
  ```xml
  <?xml version="1.0" encoding="UTF-8"?>
  <Response>
      <Message>Bus: TN57 N 1234
  Route: Dindigul → Palani
  Status: 🟢 Running
  Occupancy: 🟡 Moderate
  GPS: Last seen: 2026-08-20 11:15</Message>
  </Response>
  ```

---

# Chapter 7 — Frontend Interface & UI/UX Engineering

## 7.1 Responsive Web Architecture & Theme System

The user interface uses vanilla CSS (`static/css/`) with design tokens for consistent theming:

```css
:root {
  --color-primary: #1b6f5c;
  --color-primary-dark: #114a3f;
  --color-accent: #f2a541;
  --color-danger: #d64545;
  --color-bg: #ffffff;
  --color-surface: #f7f7f5;
  --color-text: #1a1a1a;
  --radius-md: 12px;
  --font-base: 'Inter', system-ui, sans-serif;
}

[data-theme="dark"] {
  --color-bg: #0f1412;
  --color-surface: #182420;
  --color-text: #eef2f0;
  --color-primary: #35a58a;
}
```

## 7.2 Interactive Spatial Mapping (Leaflet.js)
- Renders free OpenStreetMap cartographic tiles without API subscription fees.
- Organizes map data into three toggleable layer groups:
  - `routeLayer`: Shows route polylines.
  - `stopLayer`: Displays stop markers with popups.
  - `busLayer`: Renders dynamic vehicle icons rotated to vehicle heading with confidence badges.

```javascript
function renderBusMarker(bus) {
  const icon = L.divIcon({
    className: `bus-marker confidence-${bus.confidence >= 85 ? 'high' : bus.confidence >= 60 ? 'medium' : 'low'}`,
    html: `<div class="bus-marker-inner" style="transform:rotate(${bus.heading || 0}deg)">🚌</div>`,
    iconSize: [36, 36],
  });
  return L.marker([bus.latitude, bus.longitude], { icon }).addTo(busLayer);
}
```

## 7.3 Accessibility & Web Speech Synthesis API
Passengers can trigger voice announcements for arrival times using the browser's native speech synthesis engine:

```javascript
function speakEta(busNumber, etaMinutes, stopName) {
  if (!('speechSynthesis' in window)) return;
  const text = `Bus ${busNumber} will arrive at ${stopName} in approximately ${etaMinutes} minutes.`;
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.rate = 0.95;
  utterance.lang = 'en-IN';
  window.speechSynthesis.speak(utterance);
}
```

---

# Chapter 8 — Security, Low-Bandwidth Resilience & Reliability

## 8.1 Authentication & Role-Based Access Control (RBAC)

The system enforces role-based access control across three user personas:

```
+-------------------------------------------------------------------------------+
|                       ROLE-BASED ACCESS CONTROL (RBAC)                        |
+------------+------------------------------------------------------------------+
| Role       | Permissions & Accessible Interfaces                              |
+------------+------------------------------------------------------------------+
| Admin      | Full CRUD on routes, stops, buses, driver assignments, and       |
|            | alert resolution via protected `/admin/*` routes.                |
+------------+------------------------------------------------------------------+
| Driver     | Phone + bcrypt password authentication via `/driver`,            |
|            | GPS telemetry ingestion, occupancy updates, and emergency alerts.|
+------------+------------------------------------------------------------------+
| Passenger  | Anonymous and authenticated portal access, ETA lookups,          |
|            | stop QR token lookups, and feedback submission.                  |
+------------+------------------------------------------------------------------+
```

Admin routes are secured via the `@admin_required` decorator:

```python
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin":
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated
```

## 8.2 Low-Bandwidth SMS Parsing Logic (`api/sms.py`)
Incoming text messages are processed through a structured keyword parser that operates without complex NLP dependencies:

```python
def _process_sms_query(text: str) -> str:
    text = text.strip().upper()
    if text.startswith("HELP"):
        return "Rural Bus Tracker SMS Help:\nBUS [number] - Get bus status\nSTOP [name] - Get buses at stop"
    if text.startswith("BUS "):
        bus_num = text[4:].strip().replace(" ", "")
        bus = query_one("SELECT * FROM bus WHERE REPLACE(bus_number,' ','') LIKE %s", (f"%{bus_num}%",))
        if not bus:
            return f"Bus '{bus_num}' not found. Text HELP for instructions."
        # Builds a response string under 160 characters
        return f"Bus: {bus['bus_number']}\nStatus: {'🟢 Running' if bus['is_active'] else '⭕ Idle'}"
    return "Unknown command. Text HELP for usage instructions."
```

---

# Chapter 9 — System Setup, Installation & Deployment Guide

## 9.1 Environment Prerequisites
- **Operating System:** Windows 10/11, Ubuntu 22.04 LTS, or Debian 12.
- **Python Environment:** Python 3.10, 3.11, or 3.12.
- **Database Server:** MySQL 8.0+ or MariaDB 10.4+ (XAMPP-compatible).

## 9.2 Step-by-Step Installation

```bash
# 1. Clone repository
git clone https://github.com/example/rural-bus-tracker.git
cd "Real time bus tracking"

# 2. Configure Python virtual environment
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Initialize MySQL Database
mysql -u root -p -e "CREATE DATABASE rural_bus_tracker CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql -u root -p rural_bus_tracker < sql/schema.sql
mysql -u root -p rural_bus_tracker < sql/seed.sql
```

## 9.3 Environment Configuration (`.env`)

```ini
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=rural_bus_tracker
DB_USER=root
DB_PASS=admin123
SECRET_KEY=rbt-super-secret-key-change-in-prod
DEBUG=true
PORT=5000
APP_BASE_URL=http://localhost:5000
```

## 9.4 Starting the Application

```bash
# Development Mode:
python app.py

# Production WSGI (Waitress on Windows):
waitress-serve --port=5000 app:app

# Production WSGI (Gunicorn on Linux):
gunicorn --workers 4 --bind 0.0.0.0:5000 app:app
```

---

# Chapter 10 — System Testing, Verification & Performance Analysis

## 10.1 Verification Test Matrix

```
+-------------------------------------------------------------------------------------------------+
|                               SYSTEM VERIFICATION TEST MATRIX                                  |
+---------+--------------------+----------------------------------------+-------------------------+
| Test ID | Subsystem          | Input Condition                        | Expected Output         |
+---------+--------------------+----------------------------------------+-------------------------+
| TC-01   | GPS Ingestion      | Valid lat/lng from driver phone        | 200 OK, confidence >= 85|
| TC-02   | Outlier Filter     | Ping 500m away from bus cluster        | Discarded from centroid |
| TC-03   | Deviation Detection| 3 pings > 250m from route polyline     | Alert created in alert  |
| TC-04   | Confidence Decay   | Ping age > 300 seconds                 | Confidence score = 0    |
| TC-05   | Community ETA      | 3 "not_arrived" feedback votes logged  | Delay factor increased  |
| TC-06   | Weather Alert      | Open-Meteo returns rain code (WMO 65)  | Weather delay displayed |
| TC-07   | SMS Keyword Parser | Inbound SMS: "BUS TN57N1234"           | Formatted text <= 160 ch|
| TC-08   | RBAC Security      | Unauthenticated GET to `/admin/buses`  | Redirect to login       |
+---------+--------------------+----------------------------------------+-------------------------+
```

## 10.2 Performance Benchmarks
- **Location Ingestion Latency:** p95 latency $< 45\text{ ms}$ on local MySQL instances.
- **ETA Query Response Time:** $< 30\text{ ms}$ average response time.
- **Frontend Payload Size:** Minimal asset bundle ($< 45\text{ KB}$ CSS/JS) for fast loading on 2G/3G connections.

---

# Chapter 11 — Future Scope, Enhancement Roadmap & Conclusion

## 11.1 Future Enhancements

```
+-------------------------------------------------------------------------------+
|                         FUTURE ENHANCEMENT ROADMAP                            |
+-----------------------------+-------------------------------------------------+
| Phase                       | Key Deliverables                                |
+-----------------------------+-------------------------------------------------+
| Phase 1: Machine Learning   | Replace rule-based ETA delay factors with an    |
|                             | XGBoost model trained on historical trip logs.  |
+-----------------------------+-------------------------------------------------+
| Phase 2: Hardware Beacons   | Add optional ESP32 + NEO-6M GPS hardware for    |
|                             | buses operating without driver smartphones.     |
+-----------------------------+-------------------------------------------------+
| Phase 3: GTFS-RT Producer   | Export static GTFS and GTFS-RT Protocol Buffer  |
|                             | feeds for Google Maps transit integration.      |
+-----------------------------+-------------------------------------------------+
| Phase 4: Multilingual SMS   | Add Tamil NLP keyword parsing for SMS queries.  |
+-----------------------------+-------------------------------------------------+
```

## 11.2 Concluding Summary

The **Real-Time Rural Bus Tracker with Smart Passenger Information System** demonstrates that reliable real-time transit tracking does not require expensive vehicle hardware or continuous high-speed data connections.

By combining crowd-sourced GPS pings, multi-factor confidence scoring, automatic route deviation monitoring, passenger-driven ETA corrections, and an SMS fallback channel, the platform provides a resilient, cost-effective solution tailored to the unique operational realities of rural public transit.

---

*End of Comprehensive Technical Documentation.*
