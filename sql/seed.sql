-- =============================================================
-- Real-Time Rural Bus Tracker — Seed / Sample Data (Dindigul District)
-- Run AFTER schema.sql:  mysql -u root -p rural_bus_tracker < seed.sql
-- Dataset configured specifically for Dindigul District, Tamil Nadu.
-- =============================================================

USE rural_bus_tracker;

-- -------------------------------------------------------------------
-- Drivers (passwords are bcrypt of "password123")
-- -------------------------------------------------------------------
INSERT INTO driver (name, phone, password_hash) VALUES
('Rajesh Kumar',   '9876543210', '$2b$12$2CAZ6aujuU6xH4pV6ym8jOwCbwoPjYBg1q6ENXJUo2Oi8d6mZhxoW'),
('Murugan Selvam', '9876543211', '$2b$12$2CAZ6aujuU6xH4pV6ym8jOwCbwoPjYBg1q6ENXJUo2Oi8d6mZhxoW'),
('Anbu Arasan',    '9876543212', '$2b$12$2CAZ6aujuU6xH4pV6ym8jOwCbwoPjYBg1q6ENXJUo2Oi8d6mZhxoW'),
('Senthil Nathan', '9876543213', '$2b$12$2CAZ6aujuU6xH4pV6ym8jOwCbwoPjYBg1q6ENXJUo2Oi8d6mZhxoW');

-- -------------------------------------------------------------------
-- Routes with polylines (Dindigul District Region, Tamil Nadu)
-- Waypoints trace highways connecting major towns and rural halts in Dindigul.
-- -------------------------------------------------------------------
INSERT INTO route (route_name, start_place, destination, distance_km, path_polyline) VALUES
(
  'Route 1 - Dgl to Palani',
  'Dindigul',
  'Palani',
  58.5,
  '[[10.3624,77.9695],[10.3200,77.9500],[10.2798,77.9312],[10.3600,77.9000],[10.4411,77.8715],[10.4816,77.7478],[10.4721,77.6521],[10.4498,77.5204]]'
),
(
  'Route 2 - Dgl to Kodaikanal',
  'Dindigul',
  'Kodaikanal',
  92.0,
  '[[10.3624,77.9695],[10.2500,77.9000],[10.1633,77.8542],[10.1611,77.7606],[10.1668,77.5855],[10.2642,77.5412],[10.2381,77.4892]]'
),
(
  'Route 3 - Dgl to Natham',
  'Dindigul',
  'Natham',
  36.0,
  '[[10.3624,77.9695],[10.3400,78.0100],[10.3211,78.0722],[10.2915,78.1412],[10.2289,78.2325]]'
),
(
  'Route 4 - Dgl to Vedasandur',
  'Dindigul',
  'Vedasandur',
  22.5,
  '[[10.3624,77.9695],[10.4000,77.9750],[10.4285,77.9812],[10.4800,77.9650],[10.5312,77.9547]]'
);

-- -------------------------------------------------------------------
-- Buses (TN-57 Dindigul RTO vehicle registration numbers)
-- -------------------------------------------------------------------
INSERT INTO bus (bus_number, route_id, driver_id, occupancy_status, is_active) VALUES
('TN57 N 1234', 1, 1, 'Moderate', 1),
('TN57 N 5678', 1, 2, 'Empty',    0),
('TN57 N 9012', 2, 3, 'Full',     1),
('TN57 N 3456', 3, 4, 'Empty',    1),
('TN57 N 7890', 4, NULL, 'Empty', 0);

-- -------------------------------------------------------------------
-- Bus Stops (Dindigul District physical stops with GPS coords and QR tokens)
-- -------------------------------------------------------------------
INSERT INTO bus_stop (name, village, latitude, longitude, qr_token) VALUES
('Dindigul Central Bus Stand', 'Dindigul Town',    10.3624, 77.9695, 'qr-dgl-001'),
('Chinnalapatti Stop',        'Chinnalapatti',    10.2798, 77.9312, 'qr-clp-002'),
('Reddiarchatram Stop',       'Reddiarchatram',   10.4411, 77.8715, 'qr-rcm-003'),
('Oddanchatram Bus Stand',    'Oddanchatram',     10.4816, 77.7478, 'qr-odc-004'),
('Palani Bus Stand',          'Palani',           10.4498, 77.5204, 'qr-pln-005'),
('Nilakottai Stop',           'Nilakottai',       10.1633, 77.8542, 'qr-nkt-006'),
('Batlagundu Bus Stand',      'Batlagundu',       10.1611, 77.7606, 'qr-bgd-007'),
('Kodaikanal Bus Stand',      'Kodaikanal',       10.2381, 77.4892, 'qr-kdk-008'),
('Shanarpatti Junction',      'Shanarpatti',      10.3211, 78.0722, 'qr-snp-009'),
('Natham Bus Stand',          'Natham',           10.2289, 78.2325, 'qr-ntm-010'),
('Thadicombu Temple Stop',     'Thadicombu',       10.4285, 77.9812, 'qr-tdc-011'),
('Vedasandur Bus Stand',      'Vedasandur',       10.5312, 77.9547, 'qr-vds-012');

-- -------------------------------------------------------------------
-- Route-Stop mappings
-- Route 1: Dindigul → Palani via Oddanchatram
-- -------------------------------------------------------------------
INSERT INTO route_stop (route_id, stop_id, stop_order, scheduled_time) VALUES
(1, 1, 1, '06:00:00'),   -- Dindigul Central
(1, 2, 2, '06:20:00'),   -- Chinnalapatti
(1, 3, 3, '06:45:00'),   -- Reddiarchatram
(1, 4, 4, '07:15:00'),   -- Oddanchatram
(1, 5, 5, '08:00:00');   -- Palani

-- Route 2: Dindigul → Kodaikanal via Batlagundu
INSERT INTO route_stop (route_id, stop_id, stop_order, scheduled_time) VALUES
(2, 1, 1, '06:30:00'),   -- Dindigul Central
(2, 6, 2, '07:05:00'),   -- Nilakottai
(2, 7, 3, '07:35:00'),   -- Batlagundu
(2, 8, 4, '09:15:00');   -- Kodaikanal

-- Route 3: Dindigul → Natham
INSERT INTO route_stop (route_id, stop_id, stop_order, scheduled_time) VALUES
(3, 1, 1, '07:00:00'),   -- Dindigul Central
(3, 9, 2, '07:30:00'),   -- Shanarpatti
(3, 10, 3, '08:15:00');  -- Natham

-- Route 4: Dindigul → Vedasandur
INSERT INTO route_stop (route_id, stop_id, stop_order, scheduled_time) VALUES
(4, 1, 1, '08:00:00'),   -- Dindigul Central
(4, 11, 2, '08:20:00'),  -- Thadicombu
(4, 12, 3, '08:50:00');  -- Vedasandur

-- -------------------------------------------------------------------
-- Sample Location pings for Bus 1 (TN57 N 1234, active near Oddanchatram)
-- -------------------------------------------------------------------
INSERT INTO location (bus_id, latitude, longitude, source_type, accuracy_radius, confidence_score, speed_kmh, recorded_at) VALUES
(1, 10.4780, 77.7550, 'driver_ping',    10.0, 92, 45.0, NOW() - INTERVAL 30 SECOND),
(1, 10.4795, 77.7520, 'driver_ping',     8.5, 95, 42.0, NOW() - INTERVAL 20 SECOND),
(1, 10.4810, 77.7490, 'passenger_ping', 20.0, 78, 38.0, NOW() - INTERVAL 10 SECOND),
(1, 10.4816, 77.7478, 'driver_ping',     6.0, 98, 40.0, NOW() - INTERVAL 3 SECOND);

-- Sample pings for Bus 3 (TN57 N 9012, active on Kodaikanal Ghat Road near Batlagundu)
INSERT INTO location (bus_id, latitude, longitude, source_type, accuracy_radius, confidence_score, speed_kmh, recorded_at) VALUES
(3, 10.1620, 77.7580, 'driver_ping', 14.0, 88, 32.0, NOW() - INTERVAL 40 SECOND),
(3, 10.1650, 77.7500, 'driver_ping', 11.0, 90, 30.0, NOW() - INTERVAL 20 SECOND),
(3, 10.1668, 77.5855, 'driver_ping',  8.0, 94, 28.0, NOW() - INTERVAL 5 SECOND);

-- Sample pings for Bus 4 (TN57 N 3456, active near Shanarpatti on Natham Road)
INSERT INTO location (bus_id, latitude, longitude, source_type, accuracy_radius, confidence_score, speed_kmh, recorded_at) VALUES
(4, 10.3300, 78.0400, 'driver_ping', 12.0, 89, 44.0, NOW() - INTERVAL 25 SECOND),
(4, 10.3211, 78.0722, 'driver_ping',  7.0, 96, 40.0, NOW() - INTERVAL 6 SECOND);

-- -------------------------------------------------------------------
-- Sample Alerts for Dindigul District
-- -------------------------------------------------------------------
INSERT INTO alert (bus_id, alert_type, message, is_active) VALUES
(3, 'Weather', 'Dense fog & heavy mist reported on Kodaikanal Ghat Road — buses operating at reduced speed', 1),
(1, 'Delay',   'Heavy market traffic near Oddanchatram bus stand — 15 min delay expected', 1);

-- -------------------------------------------------------------------
-- Sample ETA Feedback
-- -------------------------------------------------------------------
INSERT INTO eta_feedback (bus_id, stop_id, feedback_type, submitted_at) VALUES
(1, 4, 'not_arrived', NOW() - INTERVAL 35 MINUTE),
(1, 4, 'not_arrived', NOW() - INTERVAL 20 MINUTE),
(1, 4, 'just_passed', NOW() - INTERVAL 5 MINUTE);

-- -------------------------------------------------------------------
-- Sample Trip records
-- -------------------------------------------------------------------
INSERT INTO trip (bus_id, driver_id, start_time, status) VALUES
(1, 1, NOW() - INTERVAL 90 MINUTE, 'active'),
(3, 3, NOW() - INTERVAL 75 MINUTE, 'active'),
(4, 4, NOW() - INTERVAL 45 MINUTE, 'active');

-- -------------------------------------------------------------------
-- Sample Passengers (password: "passenger123")
-- -------------------------------------------------------------------
INSERT INTO passenger (name, phone, password_hash) VALUES
('Priya Devi',    '9600001111', '$2b$12$AUedGxBsLdtVIU86tqTa8Om1rl0oFOjb6/f..TXi91v/xtxfJVZs2'),
('Suresh Babu',   '9600002222', '$2b$12$AUedGxBsLdtVIU86tqTa8Om1rl0oFOjb6/f..TXi91v/xtxfJVZs2'),
('Meena Lakshmi', '9600003333', '$2b$12$AUedGxBsLdtVIU86tqTa8Om1rl0oFOjb6/f..TXi91v/xtxfJVZs2');
