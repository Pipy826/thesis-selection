-- Indexes for the current backend schema.
-- Run this after the SQLAlchemy-created tables exist.

CREATE INDEX ix_topic_activity_status_id
    ON thesis_topic (activity_id, status, id);

CREATE INDEX ix_topic_activity_status_major
    ON thesis_topic (activity_id, status, major_code, major_name);

CREATE INDEX ix_student_activity_major_active
    ON student (activity_id, major_code, active);

CREATE INDEX ix_reservation_activity_status_expires
    ON topic_reservation (activity_id, status, expires_at);

CREATE INDEX ix_reservation_activity_student_status
    ON topic_reservation (activity_id, student_id, status);

CREATE INDEX ix_reservation_activity_topic_status
    ON topic_reservation (activity_id, topic_id, status);

CREATE INDEX ix_selection_activity_student_status
    ON thesis_selection (activity_id, student_id, status);

CREATE INDEX ix_selection_activity_topic_status
    ON thesis_selection (activity_id, topic_id, status);

CREATE INDEX ix_operation_log_module_object_created
    ON operation_log (module, object_no, created_at);
