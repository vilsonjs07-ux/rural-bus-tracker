# Real-Time Rural Bus Tracker with Smart Passenger Information System

A full-stack web application built to address rural bus tracking challenges (poor internet connectivity, lack of electronic display hardware at stops, etc.).

## Core Features
1. **Crowd-Sourced GPS**: Aggregates pings from drivers and passengers; cleans outliers.
2. **Confidence-Scored Location**: Displays location accuracy (0–100%) based on GPS recency, precision, and route conformance.
3. **Route-Deviation Detection**: Automatically flags route deviations without driver interaction.
4. **Community ETA Correction**: Adjusts ETAs dynamically based on passenger votes ("Bus not here yet" / "Bus just passed").
5. **SMS Low-Bandwidth Mode**: Automatically switches to text-only mode and displays SMS search options when connection degrades.
6. **Supporting features**: Bus Occupancy status, Emergency alerts, Stop QR Code tracker, Nearby Stop locator, Voice Announcements.

---

## Tech Stack
- **Backend**: Python 3 + Flask
- **Database**: MySQL (XAMPP-compatible)
- **Frontend**: HTML5, Vanilla CSS, JS + Leaflet (OpenStreetMap)

---

## Setup Instructions

### 1. Database Setup
1. Start MySQL (e.g. via XAMPP Control Panel).
2. Create a database named `rural_bus_tracker` with utf8mb4 encoding:
   ```sql
   CREATE DATABASE rural_bus_tracker CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
3. Import the schema:
   ```bash
   mysql -u root rural_bus_tracker < sql/schema.sql
   ```
4. Seed the database with sample routes, stops, and active buses:
   ```bash
   mysql -u root rural_bus_tracker < sql/seed.sql
   ```

### 2. Python Setup & Running
1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Start the Flask server:
   ```bash
   python app.py
   ```
3. Open the web interface in your browser:
   ```url
   http://localhost:5000
   ```

### 3. Demo Credentials
- **Admin**: `admin` / `admin123`
- **Driver**: Login with phone `9876543210` / password `password123`
- **Passenger**: Login with phone `9600001111` / password `passenger123`
