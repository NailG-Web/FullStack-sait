import flask
import json
import os
from base import base
import pymysql
from pymysql.cursors import DictCursor
from test_system import Pascal_Code_Checker as PCC

app = flask.Flask(__name__, template_folder='../templates', static_folder='../static')
app.secret_key = os.environ.get('MY_FLASK_SECRET_KEY', 'default_local_key')


def Data_Base_Connection():
    connection = pymysql.connect(
        host=os.environ.get('DB_HOST'),
        port=int(os.environ.get('DB_PORT', 4000)),
        user=os.environ.get('DB_USER'),
        password=os.environ.get('DB_PASSWORD'),
        database=os.environ.get('DB_NAME'),
        charset='utf8mb4',
        cursorclass=DictCursor,
        ssl={'ca': '/etc/ssl/certs/ca-certificates.crt'},
        autocommit=False,
    )
    return connection


def tasks_num() -> int:
    Data_Base = Data_Base_Connection()
    with Data_Base.cursor() as cursor:
        cursor.execute('SELECT COUNT(*) AS cnt FROM tasks')
        count = cursor.fetchone()['cnt']
    Data_Base.close()
    return count


@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if flask.request.method == 'POST':
        user_login = flask.request.form.get('login')
        user_password = flask.request.form.get('password')

        user_login_r = flask.request.form.get('login-r')
        user_password_r = flask.request.form.get('password-r')
        user_name_r = flask.request.form.get('name-r')
        user_surname_r = flask.request.form.get('surname-r') or ''

        if user_login and user_password:
            Data_Base = Data_Base_Connection()
            with Data_Base.cursor() as cursor:
                cursor.execute(
                    'SELECT * FROM users WHERE login = %s AND password = %s',
                    (user_login, user_password),
                )
                user = cursor.fetchone()
            Data_Base.close()

            if user:
                flask.session['login'] = user['login']
                flask.session['password'] = user['password']
                flask.session['name'] = user['name']
                flask.session['surname'] = user['surname']
                flask.session['task-complated'] = user['task_complated']
                return flask.redirect(flask.url_for('dashboard'))

            return flask.render_template('login.html', error='Неверный логин или пароль!')

        elif user_login_r and user_password_r and user_name_r:
            Data_Base = Data_Base_Connection()
            try:
                with Data_Base.cursor() as cursor:
                    cursor.execute(
                        '''
                        INSERT INTO users (login, password, name, surname)
                        VALUES (%s, %s, %s, %s)
                        ''',
                        (user_login_r, user_password_r, user_name_r, user_surname_r),
                    )
                Data_Base.commit()

                flask.session['login'] = user_login_r
                flask.session['password'] = user_password_r
                flask.session['name'] = user_name_r
                flask.session['surname'] = user_surname_r
                flask.session['task-complated'] = 0
                return flask.redirect(flask.url_for('dashboard'))

            except pymysql.IntegrityError:
                return flask.render_template('login.html', error='Данный логин уже занят!')
            finally:
                Data_Base.close()

    return flask.render_template('login.html')


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'login' not in flask.session:
        return flask.redirect(flask.url_for('login'))

    Data_Base = Data_Base_Connection()
    with Data_Base.cursor() as cursor:
        cursor.execute(
            '''
            SELECT t.id, t.title, COALESCE(ut.task_status, 'f') AS task_status 
            FROM tasks t LEFT JOIN user_tasks ut ON t.id = ut.task_id AND ut.login = %s
            ''',
            (flask.session['login'],),
        )
        tasks = cursor.fetchall()

        cursor.execute(
            '''
            SELECT task_complated, name, surname FROM users
            WHERE login = %s
            ''',
            (flask.session['login'],),
        )
        info = cursor.fetchone()
    Data_Base.close()

    return flask.render_template(
        'dashboard.html',
        tasks=tasks,
        info=info,
        count=tasks_num(),
        **flask.session,
    )


@app.route('/get_task/<int:id>', methods=['GET'])
def give_task_to_js(id):
    if 'login' not in flask.session:
        return flask.jsonify({'status': 401, 'message': 'Сессия истекла!'})
    if id <= 0 or id > tasks_num():
        return flask.jsonify({'status': False, 'message': 'Неверный ID задачи!'}), 404

    try:
        Data_Base = Data_Base_Connection()
        with Data_Base.cursor() as cursor:
            cursor.execute('SELECT title, text FROM tasks WHERE id = %s', (id,))
            task = cursor.fetchone()
        Data_Base.close()

        if task is None:
            return flask.jsonify({'status': False, 'message': 'Задача не найдена!'}), 404
        return flask.jsonify({'title': task['title'], 'text': task['text']})
    except Exception:
        return flask.jsonify(
            {'status': False, 'message': 'Внутренняя ошибка сервера. Попробуйте позже!'}
        ), 500


@app.route('/check_task/<int:id>', methods=['POST'])
def check_code(id):
    if 'login' not in flask.session:
        return flask.jsonify({'status': 401, 'message': 'Сессия истекла!', 'serverfault': False})
    if id <= 0 or id > tasks_num():
        return flask.jsonify({'status': False, 'message': 'Неверный ID задачи!', 'serverfault': False}), 404

    data = flask.request.get_json()
    if not data or 'code' not in data:
        return flask.jsonify({'status': False, 'message': 'Напишите код перед отправкой!', 'serverfault': False}), 400

    user_code = data['code']
    user_login = flask.session.get('login')

    try:
        Data_Base = Data_Base_Connection()
        with Data_Base.cursor() as cursor:
            cursor.execute('SELECT inputs, outputs FROM tasks WHERE id = %s', (id,))
            task = cursor.fetchone()
        Data_Base.close()

        if not task:
            return flask.jsonify({'status': False, 'message': 'Задача не найдена!', 'serverfault': False}), 404

        inputs, outputs = json.loads(task['inputs']), json.loads(task['outputs'])
        success, message, error = PCC(user_code, inputs, outputs, user_login)
        error = False if error is None else error
        status = 't' if success else 'f'

        Data_Base = Data_Base_Connection()
        with Data_Base.cursor() as cursor:
            # Вместо INSERT OR REPLACE в MySQL/TiDB используется ON DUPLICATE KEY UPDATE
            cursor.execute(
                '''
                INSERT INTO user_tasks (login, task_id, task_status)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE task_status = VALUES(task_status)
                ''',
                (user_login, id, status),
            )
            if success:
                cursor.execute(
                    '''
                    SELECT COUNT(*) AS cnt FROM user_tasks WHERE login = %s AND task_status = 't'
                    ''',
                    (user_login,),
                )
                complated_tasks = cursor.fetchone()['cnt']
                cursor.execute(
                    'UPDATE users SET task_complated = %s WHERE login = %s',
                    (complated_tasks, user_login),
                )
                flask.session['task-complated'] = complated_tasks
        Data_Base.commit()
        Data_Base.close()

        return flask.jsonify({'status': success, 'message': message, 'serverfault': error})
    except Exception as e:
        return flask.jsonify(
            {
                'status': False,
                'message': 'Внутренняя ошибка сервера. Попробуйте позже!',
                'serverfault': str(e),
            }
        )


@app.route('/admin/route/createtask', methods=['GET', 'POST'])
def admin_func():
    if 'login' not in flask.session or flask.session['login'] != 'adminaccount':
        return flask.render_template('login.html', error='Сессия истекла!')

    if flask.request.method == 'POST':
        title = flask.request.form.get('title') or 'Нет имени в настоящий момент'
        text = flask.request.form.get('if') or 'Условие не было добавлено'
        inputs = flask.request.form.get('inputs') or ''
        outputs = flask.request.form.get('outputs') or ''

        if title and text:
            try:
                json_inputs = json.dumps([i.strip() for i in inputs.split('\n') if i.strip()])
                json_outputs = json.dumps([o.strip() for o in outputs.split('\n') if o.strip()])

                Data_Base = Data_Base_Connection()
                with Data_Base.cursor() as cursor:
                    cursor.execute(
                        '''
                        INSERT INTO tasks (title, text, inputs, outputs)
                        VALUES (%s, %s, %s, %s)
                        ''',
                        (title, text, json_inputs, json_outputs),
                    )
                Data_Base.commit()
                Data_Base.close()

                return flask.redirect(flask.url_for('dashboard'))
            except Exception as error:
                return f'Ошибка: {error}'
    return flask.render_template('admin.html')


if __name__ == '__main__':
    base(Data_Base_Connection())
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
