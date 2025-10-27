from flask import Flask, render_template, redirect, request, session, flash, get_flashed_messages, url_for, jsonify
from flask_bcrypt import Bcrypt
import pymysql
import os

app=Flask(__name__)
bcrypt = Bcrypt(app)
app.secret_key = os.getenv('SECRET_KEY')

def get_db_connection_credential():
    return pymysql.connect(
        host=os.getenv('db_host'),
        user=os.getenv('db_user_manager'),
        password=os.getenv('db_password'),
        database=os.getenv('db_name'),
        cursorclass=pymysql.cursors.DictCursor
    )

def get_db_connection_search():
    return pymysql.connect(
        host=os.getenv('db_host'),
        user=os.getenv('db_search'),
        password=os.getenv('db_password'),
        database=os.getenv('db_name'),
        cursorclass=pymysql.cursors.DictCursor

    )

#Starting page
@app.route('/')
def home():
    return render_template('index.html')

#handles when users click "sign up" button
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if not username or not password:
            flash("Please fill out all fields.")
            return redirect(url_for('register'))
        
        hashed_pw = bcrypt.generate_password_hash(password)

        conn = None
        try:
            conn = get_db_connection_credential()
            with conn.cursor() as cursor:
                sql = "INSERT INTO app_users (username, password_hash) VALUES (%s, %s)"
                cursor.execute(sql, (username, hashed_pw))
            conn.commit()
        except pymysql.err.IntegrityError:
            #Username exists
            flash("Username already exists")
            return redirect(url_for('register'))
        except Exception as e:
            print("Signup error:", e)
            flash("Sorry, we ran into a problem. Try again later")
            return redirect(url_for('register'))
        finally:
            conn.close()

        return redirect('/login')
    
    return render_template('register.html')

#handles when users click "sign in" button
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if not username or not password:
           flash("Please enter both username and password")
           return redirect(url_for('login'))
        
        conn = None
        try:
            conn = get_db_connection_credential()
            with conn.cursor() as cursor:
                sql = "SELECT * FROM app_users WHERE username = %s"
                cursor.execute(sql, (username,))
                user = cursor.fetchone()
        except Exception as e:
            print("Login DB error:", e)
            return render_template('login.html', error="Internal error. Try again later.")
        finally:
            conn.close()

        if user:
            if bcrypt.check_password_hash(user['password_hash'], password):
                session['username'] = user['username']
                return redirect('/')
            else:
                flash("Incorrect username or password")
                return redirect(url_for('login'))
        else:
            flash("Incorrect username or password")
            return redirect(url_for('login'))
            
    return render_template('login.html')

@app.context_processor
def signed_in_user():
    return dict(current_user=session.get('username'))

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect("/")

@app.route("/parts")
def parts():
    return render_template("/parts.html")

@app.route("/search", methods=["GET"])
def search():
    """
    Enhanced search:
    - Ignores case and spaces
    - Supports multi-word partial matching
    - Returns combined results across tables
    """
    q = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "all")

    print(f"[DEBUG] Search query: '{q}', Category: '{category}'")

    if q == "":
        return jsonify([])

    if len(q) > 200:
        return jsonify([]), 400

    # Table configurations (matching your schema)
    table_configs = {
        "case_fans": {"name_col": "name", "extra_cols": ["rpm"]},
        "cases": {"name_col": "name", "extra_cols": ["type"]},
        "cpucoolers": {"name_col": "name", "extra_cols": ["rpm_min", "rpm_max"]},
        "cpus": {"name_col": "name", "extra_cols": ["core_count", "core_clock"]},
        "gpus": {"name_col": "name", "extra_cols": ["memory"]},
        "internalharddrives": {"name_col": "name", "extra_cols": ["capacity", "type"]},
        "memory": {"name_col": "name", "extra_cols": ["speed_type", "speed_value"]},
        "motherboards": {"name_col": "name", "extra_cols": ["form_factor", "max_memory"]},
        "powersupplies": {"name_col": "name", "extra_cols": ["wattage", "modular"]},
    }

    conn = None
    cursor = None
    try:
        conn = get_db_connection_search()
        cursor = conn.cursor()
        all_results = []

        search_tables = [category] if category != "all" else list(table_configs.keys())
        terms = q.replace("  ", " ").split()

        for table in search_tables:
            if table not in table_configs:
                print(f"[WARN] Skipping unknown table: {table}")
                continue

            config = table_configs[table]
            name_col = config["name_col"]
            extra_cols = ", ".join(config["extra_cols"])
            if extra_cols:
                extra_cols = ", " + extra_cols

            conditions = " AND ".join(
                [f"REPLACE(LOWER({name_col}), ' ', '') LIKE %s" for _ in terms]
            )

            sql = f"""
                SELECT id, {name_col} AS name, price{extra_cols}, '{table}' AS category
                FROM {table}
                WHERE {conditions}
                LIMIT 15
            """

            like_terms = [f"%{term.replace(' ', '')}%" for term in terms]

            try:
                cursor.execute(sql, like_terms)
                rows = cursor.fetchall()

                if rows:
                    print(f"[DEBUG] Found {len(rows)} matches in {table}")

                    # Map tuple results to readable JSON
                    col_names = [desc[0] for desc in cursor.description]
                    for row in rows:
                        record = dict(zip(col_names, row))

                        # Keep only unique column keys (avoid table prefixes)
                        clean_record = {}
                        for key in record:
                            clean_key = key.split(".")[-1]
                            clean_record[clean_key] = record[key]

                        all_results.append(clean_record)

                else:
                    print(f"[DEBUG] No matches in {table}")

            except Exception as inner_e:
                print(f"[ERROR] Failed query for {table}: {inner_e}")

        print(f"[DEBUG]  Total combined results: {len(all_results)}")

    except Exception as e:
        print(f"[ERROR] Database error during search: {e}")
        return jsonify([]), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return jsonify(all_results)

@app.route('/feed')
def feed():
    return render_template('feed.html')

@app.route('/my_build')
def my_build():
    if 'username' not in session:
        flash("You must be signed in to view your builds.")
        return redirect('/login')
    return render_template('my_build.html')
