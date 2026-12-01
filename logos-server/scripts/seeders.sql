-- Development seed data. The seeded user's password is "pass"; add real users
-- with `PYTHONPATH=src uv run python src/create_user.py <username>`.

-- Users
INSERT INTO logos.users (username, password) VALUES
   ('jeff', '$2b$12$BYqAOxT5goQxoTMJfa/kYePnsmLDsQ4nE6TAtdP4RbAZmxouNAWoS');

-- Projects
INSERT INTO logos.projects (name, user_id)
SELECT 'Personal', u.id FROM logos.users u WHERE u.username = 'jeff';
