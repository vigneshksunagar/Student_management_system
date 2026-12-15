db = db.getSiblingDB("cab_governance_db");

db.createCollection("change_requests");
db.createCollection("cab_reviews");
db.createCollection("counters");
db.createCollection("users");

db.change_requests.createIndex({ cr_number: 1 }, { unique: true });
db.change_requests.createIndex({ id: 1 }, { unique: true });
db.users.createIndex({ username: 1 }, { unique: true });

if (db.change_requests.countDocuments({}) === 0) {
  db.change_requests.insertMany([
    {
      id: 101,
      cr_number: "CR-2026-101",
      title: "Zero-Downtime Auth Token Rotation",
      service_name: "Auth Service",
      owner: "Rahul",
      submitted_by: "rahul",
      environment: "Production",
      risk_level: "High",
      release_window: "2026-12-18 01:00 UTC",
      rollback_plan: "Revert JWT signing key alias and drain pods.",
      status: "Approved",
      created_at: new Date()
    },
    {
      id: 102,
      cr_number: "CR-2026-102",
      title: "TLS 1.3 Gateway Policy Upgrade",
      service_name: "API Gateway",
      owner: "Priya",
      submitted_by: "priya",
      environment: "Production",
      risk_level: "Medium",
      release_window: "2026-12-19 03:00 UTC",
      rollback_plan: "Restore previous Nginx ingress TLS configmap.",
      status: "Pending CAB",
      created_at: new Date()
    },
    {
      id: 103,
      cr_number: "CR-2026-103",
      title: "Read-Replica Failover Tuning",
      service_name: "Database Cluster",
      owner: "Arjun",
      submitted_by: "rahul",
      environment: "Staging",
      risk_level: "Low",
      release_window: "2026-12-20 04:00 UTC",
      rollback_plan: "Reset replica lag threshold parameter group.",
      status: "Pending CAB",
      created_at: new Date()
    }
  ]);

  db.cab_reviews.insertOne({
    id: 1,
    change_id: 101,
    reviewer: "CAB Chair",
    decision: "Approved",
    comments: "Rollback drill verified in staging.",
    reviewed_at: new Date()
  });

  db.counters.insertMany([
    { _id: "change_requests", seq: 103 },
    { _id: "cab_reviews", seq: 1 }
  ]);
}
