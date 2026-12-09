INSERT INTO users (id, full_name, email, password_hash, role) VALUES
    (1, 'Admin Agencia', 'admin@viajesaventura.test', 'seed-placeholder-no-login', 'admin'),
    (2, 'Ana Rojas', 'ana@correo.test', 'seed-placeholder-no-login', 'client'),
    (3, 'Pedro Soto', 'pedro@correo.test', 'seed-placeholder-no-login', 'client'),
    (4, 'Carla Díaz', 'carla@correo.test', 'seed-placeholder-no-login', 'client');

INSERT INTO destinations (id, name, country, description, active) VALUES
    (1, 'Santiago', 'Chile', 'Capital de Chile, a los pies de la cordillera.', 1),
    (2, 'Buenos Aires', 'Argentina', 'Capital de Argentina, tango y cultura.', 1),
    (3, 'Mendoza', 'Argentina', 'Viñedos y montaña.', 1),
    (4, 'Valparaíso', 'Chile', 'Puerto y cerros patrimoniales.', 0),
    (5, 'Montevideo', 'Uruguay', 'Capital de Uruguay, junto al Río de la Plata.', 1);

INSERT INTO packages (id, name, description, price, active) VALUES
    (1, 'Ruta del Vino', 'Santiago, Mendoza y Buenos Aires.', 450000, 1),
    (2, 'Costa y Capital', 'Santiago y Valparaíso.', 300000, 0),
    (3, 'Andes Express', 'Mendoza y Santiago.', 250000, 1);

INSERT INTO itinerary_stops (id, package_id, destination_id, visit_order) VALUES
    (1, 1, 1, 1),
    (2, 1, 3, 2),
    (3, 1, 2, 3),
    (4, 2, 1, 1),
    (5, 2, 4, 2),
    (6, 3, 3, 1),
    (7, 3, 1, 2);

INSERT INTO departures (id, package_id, start_date, end_date, total_slots) VALUES
    (1, 1, '2026-01-10', '2026-01-17', 10),
    (2, 1, '2026-11-20', '2026-11-27', 3),
    (3, 1, '2027-02-05', '2027-02-12', 12),
    (4, 2, '2026-03-01', '2026-03-05', 8),
    (5, 3, '2027-03-10', '2027-03-15', 6);

INSERT INTO reservations (id, user_id, departure_id, unit_price, total_cost, status, contact_phone, created_at) VALUES
    (1, 2, 2, 450000, 900000, 'confirmed', '+56 912345678', '2026-10-01 10:00:00'),
    (2, 4, 2, 450000, 450000, 'confirmed', '+56 987654321', '2026-10-02 12:30:00'),
    (3, 3, 1, 450000, 900000, 'confirmed', '+54 1123456789', '2025-12-01 09:15:00'),
    (4, 2, 4, 300000, 300000, 'confirmed', '+56 912345678', '2026-02-01 18:00:00'),
    (5, 3, 3, 450000, 900000, 'cancelled', '+54 1123456789', '2026-11-01 11:00:00'),
    (6, 4, 3, 450000, 450000, 'confirmed', '+56 987654321', '2026-11-10 16:45:00');

INSERT INTO passengers (id, reservation_id, full_name, document_id) VALUES
    (1, 1, 'Ana Rojas', '111111111'),
    (2, 1, 'Luis Rojas', '222222222'),
    (3, 2, 'Carla Díaz', '333333333'),
    (4, 3, 'Pedro Soto', '444444444'),
    (5, 3, 'Marta Soto', '555555555'),
    (6, 4, 'Ana Rojas', '111111111'),
    (7, 5, 'Pedro Soto', '444444444'),
    (8, 5, 'Marta Soto', '555555555'),
    (9, 6, 'Carla Díaz', '333333333');

INSERT INTO stage_progress
    (id, passenger_id, itinerary_stop_id, status, started_at, completed_at, recorded_by, completed_by) VALUES
    (1, 4, 1, 'completed', '2026-01-10 08:00:00', '2026-01-12 18:00:00', 1, 1),
    (2, 4, 2, 'completed', '2026-01-12 19:00:00', '2026-01-15 18:00:00', 1, 1),
    (3, 4, 3, 'completed', '2026-01-15 19:00:00', '2026-01-17 12:00:00', 1, 1),
    (4, 5, 1, 'completed', '2026-01-10 08:00:00', '2026-01-12 18:00:00', 1, 1),
    (5, 5, 2, 'completed', '2026-01-12 19:00:00', '2026-01-15 18:00:00', 1, 1),
    (6, 5, 3, 'completed', '2026-01-15 19:00:00', '2026-01-17 12:00:00', 1, 1),
    (7, 6, 4, 'completed', '2026-03-01 08:00:00', '2026-03-03 18:00:00', 1, 1),
    (8, 6, 5, 'completed', '2026-03-03 19:00:00', '2026-03-05 12:00:00', 1, 1),
    (9, 1, 1, 'completed', '2026-11-20 08:00:00', '2026-11-22 18:00:00', 1, 1),
    (10, 1, 2, 'in_progress', '2026-11-22 19:00:00', NULL, 1, NULL),
    (11, 2, 1, 'completed', '2026-11-20 08:00:00', '2026-11-22 18:00:00', 1, 1),
    (12, 2, 2, 'in_progress', '2026-11-22 19:00:00', NULL, 1, NULL),
    (13, 3, 1, 'completed', '2026-11-20 08:00:00', '2026-11-22 18:00:00', 1, 1),
    (14, 3, 2, 'in_progress', '2026-11-22 19:00:00', NULL, 1, NULL);
