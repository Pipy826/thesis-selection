CREATE TABLE IF NOT EXISTS batches (
    id INT PRIMARY KEY AUTO_INCREMENT,
    code VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT '草稿',
    grade VARCHAR(50) NOT NULL,
    open_at DATETIME NOT NULL,
    close_at DATETIME NOT NULL,
    release_deadline_minutes INT NOT NULL DEFAULT 5,
    review_mode VARCHAR(20) NOT NULL DEFAULT 'review',
    description TEXT NOT NULL,
    created_at DATETIME NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS directions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    batch_id INT NOT NULL,
    code VARCHAR(32) NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    recommended BOOLEAN NOT NULL DEFAULT FALSE,
    visible_major_codes JSON NOT NULL,
    topic_count INT NOT NULL DEFAULT 0,
    CONSTRAINT fk_directions_batch FOREIGN KEY (batch_id) REFERENCES batches(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS students (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_no VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    major_code VARCHAR(32) NOT NULL,
    major_name VARCHAR(100) NOT NULL,
    grade VARCHAR(20) NOT NULL,
    batch_id INT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'student',
    CONSTRAINT fk_students_batch FOREIGN KEY (batch_id) REFERENCES batches(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS users (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(64) NOT NULL UNIQUE,
    display_name VARCHAR(100) NOT NULL,
    role VARCHAR(20) NOT NULL,
    password_hash VARCHAR(200) NOT NULL,
    student_id INT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL,
    CONSTRAINT fk_users_student FOREIGN KEY (student_id) REFERENCES students(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS auth_sessions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    user_id INT NOT NULL,
    created_at DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,
    CONSTRAINT fk_auth_sessions_user FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS topics (
    id INT PRIMARY KEY AUTO_INCREMENT,
    batch_id INT NOT NULL,
    direction_id INT NOT NULL,
    code VARCHAR(32) NOT NULL UNIQUE,
    title VARCHAR(300) NOT NULL,
    kind VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    teacher_name VARCHAR(80) NOT NULL,
    teacher_dept VARCHAR(100) NOT NULL,
    teacher_id VARCHAR(50) NOT NULL,
    capacity INT NOT NULL,
    occupied_count INT NOT NULL DEFAULT 0,
    reserved_count INT NOT NULL DEFAULT 0,
    summary TEXT NOT NULL,
    requirements TEXT NOT NULL,
    major_codes JSON NOT NULL,
    review_required BOOLEAN NOT NULL DEFAULT FALSE,
    created_at DATETIME NOT NULL,
    published_at DATETIME NULL,
    CONSTRAINT fk_topics_batch FOREIGN KEY (batch_id) REFERENCES batches(id),
    CONSTRAINT fk_topics_direction FOREIGN KEY (direction_id) REFERENCES directions(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS reservations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    topic_id INT NOT NULL,
    batch_id INT NOT NULL,
    status VARCHAR(30) NOT NULL,
    self_title VARCHAR(300) NOT NULL,
    reason TEXT NOT NULL,
    created_at DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,
    confirmed_at DATETIME NULL,
    CONSTRAINT fk_reservations_student FOREIGN KEY (student_id) REFERENCES students(id),
    CONSTRAINT fk_reservations_topic FOREIGN KEY (topic_id) REFERENCES topics(id),
    CONSTRAINT fk_reservations_batch FOREIGN KEY (batch_id) REFERENCES batches(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS selections (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    topic_id INT NOT NULL,
    batch_id INT NOT NULL,
    status VARCHAR(30) NOT NULL,
    source VARCHAR(30) NOT NULL,
    self_title VARCHAR(300) NOT NULL,
    version INT NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL,
    confirmed_at DATETIME NULL,
    released_at DATETIME NULL,
    reason TEXT NOT NULL,
    CONSTRAINT fk_selections_student FOREIGN KEY (student_id) REFERENCES students(id),
    CONSTRAINT fk_selections_topic FOREIGN KEY (topic_id) REFERENCES topics(id),
    CONSTRAINT fk_selections_batch FOREIGN KEY (batch_id) REFERENCES batches(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS exceptions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    batch_id INT NOT NULL,
    kind VARCHAR(30) NOT NULL,
    student_no VARCHAR(32) NOT NULL,
    student_name VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    happened_at DATETIME NOT NULL,
    action TEXT NOT NULL,
    CONSTRAINT fk_exceptions_batch FOREIGN KEY (batch_id) REFERENCES batches(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sync_records (
    id INT PRIMARY KEY AUTO_INCREMENT,
    batch_id INT NOT NULL,
    sync_no VARCHAR(50) NOT NULL,
    student_no VARCHAR(32) NOT NULL,
    data_type VARCHAR(50) NOT NULL,
    last_time DATETIME NOT NULL,
    status VARCHAR(20) NOT NULL,
    retry_count INT NOT NULL DEFAULT 0,
    error_reason TEXT NOT NULL,
    CONSTRAINT fk_sync_records_batch FOREIGN KEY (batch_id) REFERENCES batches(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS audit_logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    at DATETIME NOT NULL,
    operator VARCHAR(100) NOT NULL,
    module VARCHAR(50) NOT NULL,
    action VARCHAR(50) NOT NULL,
    object_no VARCHAR(50) NOT NULL,
    before_value TEXT NOT NULL,
    after_value TEXT NOT NULL,
    reason TEXT NOT NULL,
    trace_id VARCHAR(32) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
