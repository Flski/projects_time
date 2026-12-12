CREATE TABLE IF NOT EXISTS clients (
    id SERIAL PRIMARY KEY,
    login VARCHAR(100) NOT NULL CHECK(LENGTH(login)>=4 AND LENGTH(login)<=100),
    password_hash VARCHAR(10000) NOT NULL CHECK(LENGTH(password_hash)>=16 AND LENGTH(password_hash)<=10000),
    UNIQUE(login)
);

CREATE TABLE IF NOT EXISTS projects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL CHECK(LENGTH(name)>=1 AND LENGTH(name)<=100),
    description VARCHAR(10000) CHECK(LENGTH(description)<=10000),
    created_at VARCHAR(1000) NOT NULL CHECK(LENGTH(created_at)>=1 AND LENGTH(created_at)<=1000),
    user_id INTEGER NOT NULL,
    FOREIGN KEY (user_id) REFERENCES clients (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL CHECK(LENGTH(name)>=1 AND LENGTH(name)<=100),
    description VARCHAR(10000) CHECK(LENGTH(description)<=10000),
    status VARCHAR(100) NOT NULL CHECK(status in ('passive', 'start', 'pause', 'stop')),
    created_at VARCHAR(1000) NOT NULL CHECK(LENGTH(created_at)>=1 AND LENGTH(created_at)<=1000),
    project_id INTEGER NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS time_logs (
    id SERIAL PRIMARY KEY,
    datetime_start VARCHAR(1000) NOT NULL CHECK(LENGTH(datetime_start)>=1 AND LENGTH(datetime_start)<=1000),
    datetime_end VARCHAR(1000) CHECK(LENGTH(datetime_end)>=1 AND LENGTH(datetime_end)<=1000),
    duration VARCHAR(1000) CHECK(LENGTH(duration)>=1 AND LENGTH(duration)<=1000),
    task_id INTEGER NOT NULL,
    FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS index_login ON clients(login);
CREATE INDEX IF NOT EXISTS index_project_id ON projects(id);
CREATE INDEX IF NOT EXISTS index_task_id ON tasks(id);
