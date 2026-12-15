CREATE DATABASE IF NOT EXISTS cab_governance_db;
USE cab_governance_db;

CREATE TABLE IF NOT EXISTS change_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cr_number VARCHAR(32) NOT NULL UNIQUE,
    title VARCHAR(160) NOT NULL,
    service_name VARCHAR(80) NOT NULL,
    owner VARCHAR(120) NOT NULL,
    environment VARCHAR(32) NOT NULL,
    risk_level VARCHAR(24) NOT NULL,
    release_window VARCHAR(64) NOT NULL,
    rollback_plan TEXT NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'Pending CAB',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cab_reviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    change_id INT NOT NULL,
    reviewer VARCHAR(120) NOT NULL,
    decision VARCHAR(32) NOT NULL,
    comments TEXT,
    reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_review_change
        FOREIGN KEY (change_id) REFERENCES change_requests(id)
        ON DELETE CASCADE
);

INSERT IGNORE INTO change_requests
    (id, cr_number, title, service_name, owner, environment, risk_level, release_window, rollback_plan, status)
VALUES
    (101, 'CR-2026-101', 'Zero-Downtime Auth Token Rotation', 'Auth Service', 'Rahul', 'Production', 'High', '2026-12-18 01:00 UTC', 'Revert JWT signing key alias and drain pods.', 'Approved'),
    (102, 'CR-2026-102', 'TLS 1.3 Gateway Policy Upgrade', 'API Gateway', 'Priya', 'Production', 'Medium', '2026-12-19 03:00 UTC', 'Restore previous Nginx ingress TLS configmap.', 'Pending CAB'),
    (103, 'CR-2026-103', 'Read-Replica Failover Tuning', 'Database Cluster', 'Arjun', 'Staging', 'Low', '2026-12-20 04:00 UTC', 'Reset replica lag threshold parameter group.', 'Pending CAB');

INSERT IGNORE INTO cab_reviews (id, change_id, reviewer, decision, comments) VALUES
    (1, 101, 'CAB Chair', 'Approved', 'Rollback drill verified in staging.');
