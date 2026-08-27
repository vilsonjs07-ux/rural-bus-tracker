-- =============================================================
-- Real-Time Rural Bus Tracker — Database Schema
-- Run this file first in phpMyAdmin or MySQL CLI:
--   mysql -u root -p < schema.sql
-- =============================================================

CREATE DATABASE IF NOT EXISTS rural_bus_tracker
  CHARACTER SET utf8 COLLATE utf8_unicode_ci;

USE rural_bus_tracker;

-- -------------------------------------------------------------------
-- Driver: transport operator staff who drive buses
-- -------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS driver (
  driver_id     INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name          VARCHAR(120)  NOT NULL,
  phone         VARCHAR(20)   NOT NULL UNIQUE,
  password_hash VARCHAR(255)  NOT NULL,
  created_at    TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -------------------------------------------------------------------
-- Route: a named path with a JSON polyline of lat/lng waypoints.
-- path_polyline stores [[lat,lng], [lat,lng], ...]
-- Used for ETA calculation and route-deviation detection.
-- -------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS route (
  route_id      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  route_name    VARCHAR(120)  NOT NULL,
  start_place   VARCHAR(120)  NOT NULL,
  destination   VARCHAR(120)  NOT NULL,
  distance_km   DECIMAL(8,2)  DEFAULT 0,
  path_polyline MEDIUMTEXT    NOT NULL COMMENT 'JSON array of [lat,lng] pairs',
  created_at    TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -------------------------------------------------------------------
-- Bus: a vehicle assigned to a route and driver
-- -------------------------------------------------------------------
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

-- -------------------------------------------------------------------
-- Bus Stop: a physical stop with GPS coords and a QR code token
-- -------------------------------------------------------------------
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

-- -------------------------------------------------------------------
-- Route-Stop junction: ordered stops on a route with scheduled time
-- -------------------------------------------------------------------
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

-- -------------------------------------------------------------------
-- Passenger: registered users (guest access also allowed)
-- -------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS passenger (
  id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name          VARCHAR(120) NOT NULL,
  phone         VARCHAR(20)  NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -------------------------------------------------------------------
-- Location: every GPS ping from driver or passenger devices.
-- confidence_score is computed server-side by engine/confidence.php
-- -------------------------------------------------------------------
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

-- -------------------------------------------------------------------
-- Alert: emergency, delay, weather, or route-deviation notifications
-- -------------------------------------------------------------------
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

-- -------------------------------------------------------------------
-- ETA Feedback: passenger taps "Bus not here yet" / "Bus just passed"
-- Used by eta_predictor.php to compute route-specific delay factors
-- -------------------------------------------------------------------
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

-- -------------------------------------------------------------------
-- Trip: log of each bus journey
-- -------------------------------------------------------------------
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

-- -------------------------------------------------------------------
-- Deviation log: auto-flagged deviations for admin review
-- -------------------------------------------------------------------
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
