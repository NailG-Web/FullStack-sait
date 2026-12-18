def base():
    conn = Data_Base_Connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            login VARCHAR(255) UNIQUE NOT NULL,
            name VARCHAR(255) NOT NULL,
            surname VARCHAR(255) NOT NULL,
            password VARCHAR(255) NOT NULL,
            task_complated INT NOT NULL DEFAULT 0
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INT PRIMARY KEY AUTO_INCREMENT,
            title VARCHAR(255) NOT NULL,
            text TEXT NOT NULL,
            inputs TEXT NOT NULL,
            outputs TEXT NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_tasks (
            login VARCHAR(255),
            task_id INT,
            task_status VARCHAR(10) DEFAULT 'f',
            PRIMARY KEY (login, task_id),
            FOREIGN KEY (login) REFERENCES users(login),
            FOREIGN KEY (task_id) REFERENCES tasks(id)
        )
    ''')

    cursor.execute('''
        INSERT IGNORE INTO users (login, name, surname, password)
        VALUES ('adminaccount', 'Наиль', 'Галязутинов', 'pass123')
    ''')

    conn.commit()
    cursor.close()
    conn.close()