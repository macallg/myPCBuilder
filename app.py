from flask import Flask, render_template, redirect, request, session, flash, get_flashed_messages, url_for, jsonify
from flask_bcrypt import Bcrypt
import pymysql
import os


app=Flask(__name__)
bcrypt = Bcrypt(app)
app.secret_key = os.getenv('SECRET_KEY')


#This function is used to connect to the database with the user_manager account
#os.getenv pulls the environment variables from Render so that they are never hard coded
def get_db_connection_credential():
    return pymysql.connect(
        host=os.getenv('db_host'),
        user=os.getenv('db_user_manager'),
        password=os.getenv('db_password'),
        database=os.getenv('db_name'),
        ##This returns each row from a query as a dictionary, making for easier access to data
        cursorclass=pymysql.cursors.DictCursor
    )


#Function to connect to the database with the search account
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
        #Pulls the username and password the user used to create an account
        username = request.form.get('username')
        password = request.form.get('password')

        #If the user did not input username or password, prompt them to do so.
        if not username or not password:
            #flash inputs a message to display on the HTML page when there is an issue
            flash("Please fill out all fields.")
            return redirect(url_for('register'))
        
        #creates a hashed version of the users password to be sent to the database
        hashed_pw = bcrypt.generate_password_hash(password)

        conn = None
        try:    
            conn = get_db_connection_credential()
            with conn.cursor() as cursor:
                sql = "INSERT INTO app_users (username, password_hash) VALUES (%s, %s)"
                #executes into the database with a prepared statement
                #Will hopefully fight back against injection, but even if sql injection happens, the passwords are hashed in the database
                cursor.execute(sql, (username, hashed_pw))
            conn.commit()
        #This integrity error will happen if someone tries to sign up with a username that is already taken
        
        except pymysql.err.IntegrityError:
            #Username exists, so alert the user that they must select another username
            flash("Username already exists, please try a different username")
            return redirect(url_for('register'))
        
        #This handles if it runs into any other issue
        except Exception as e:
            print("Signup error:", e)
            flash("Sorry, we ran into a problem. Try again later")
            return redirect(url_for('register'))
        
        finally:
            conn.close()

        #After they've signed up, make them log in
        return redirect('/login')
    
    return render_template('register.html')


#handles when users click "sign in" button
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        #Pulls the username and password the user used to create an account
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
           flash("Please enter both username and password")
           return redirect(url_for('login'))
        
        conn = None
        try:
            conn = get_db_connection_credential()
            with conn.cursor() as cursor:
                #Same as before, creates a prepared statement with the username
                sql = "SELECT * FROM app_users WHERE username = %s"
                cursor.execute(sql, (username,))
                #Stores the user info in a variable named "user"
                user = cursor.fetchone()
        
        except Exception as e:
            #Handles if an error occurs
            print("Login DB error:", e)
            flash("Internal error. Try again later.")
            return redirect(url_for('login'))
        
        finally:
            conn.close()

        if user:
            #Checks if the users attempted password matches the password hash in the database when encrypted with the same exact salt
            if bcrypt.check_password_hash(user['password_hash'], password):
                #if it does, create a new session using the users username, which is unique
                session['username'] = user['username']
                return redirect('/')
            
            else:
                #Don't let the user know whether the username or password is incorrect for added security
                #In this case, the password was incorrect for the username
                flash("Incorrect username or password")
                return redirect(url_for('login'))
        
        else:
            #In this case, username does not exist
            flash("Incorrect username or password")
            return redirect(url_for('login'))
            
    return render_template('login.html')


#This ensures that the users session is persistent across all pages
@app.context_processor
def signed_in_user():
    return dict(current_user=session.get('username'))


@app.route('/logout')
def logout():
    #When the user logs out, remove the key from the users session data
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

    
    table_configs = {
        "gpus": {"name_col": "name", "extra_cols": ["memory", "core_clock"]},
        "cpus": {"name_col": "name", "extra_cols": ["core_count", "core_clock"]},
        "motherboards": {"name_col": "name", "extra_cols": ["socket", "form_factor"]},
        "memory": {"name_col": "name", "extra_cols": ["speed_value", "modules_size"]},
        "powersupplies": {"name_col": "name", "extra_cols": ["wattage"]},
        "cases": {"name_col": "name", "extra_cols": ["type"]},
        "cpucoolers": {"name_col": "name", "extra_cols": ["rpm_min", "rpm_max"]},
        "case_fans": {"name_col": "name", "extra_cols": ["rpm_min", "rpm_max"]},
        "internalharddrives": {"name_col": "name", "extra_cols": ["efficiency", "capacity"]},
    }
    conn = None
    try:
        conn = get_db_connection_search()
        cursor = conn.cursor()
        all_results = []

       
        search_tables = [category] if category != "all" else table_configs.keys()

        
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
            cursor.execute(sql, like_terms)
            rows = cursor.fetchall()

          
            for row in rows:
                for col in config["extra_cols"]:
                    row.setdefault(col, None)

            all_results.extend(rows)

        print(f"[DEBUG] Found {len(all_results)} total results for '{q}'")

    except Exception as e:
        print(f"[ERROR] Database error during search: {e}")
        return jsonify([]), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return jsonify(all_results)


#TBD
@app.route('/feed')
def feed():
    return render_template('feed.html')


@app.route('/my_build')
def my_build():
    if 'username' not in session:
        flash("You must be signed in to view your builds.")
        return redirect('/login')
    
    user_name=session['username']
    build_id = request.args.get('build_id')
    conn = None
    try:
        conn=get_db_connection_credential()
        with conn.cursor() as cursor:
            sql_user_id = "SELECT id FROM app_users WHERE username = %s "
            cursor.execute(sql_user_id, (user_name,))
            user_id = cursor.fetchone()
            if user_id:
                user_id = user_id[0] 
            sql_name="SELECT cf.name, c.name, cpc.name, cpu.name, gpu.name, ih.name, mem.name, mot.name, pow.name" \
            " FROM " \
            "builds b INNER JOIN case_fans cf ON b.case_fan_id=cf.id " \
            "INNER JOIN cases c ON b.case_id=c.id " \
            "INNER JOIN cpucoolers cpc ON b.cpucooler_id=cpc.id " \
            "INNER JOIN cpus cpu ON b.cpu_id=cpu.id " \
            "INNER JOIN gpus gpu ON b.gpu_id=gpu.id " \
            "INNER JOIN internalharddrives ih ON b.internalharddrive_id=ih.id " \
            "INNER JOIN memory mem ON b.memory_id=mem.id " \
            "INNER JOIN motherboards mot ON b.motherboard_id=mot.id " \
            "INNER JOIN powersupplies pow ON b.powersupply_id=pow.id " \
            "WHERE b.user_id = %s AND b.build_id = %s "
            cursor.execute(sql_name, (user_id, build_id))
            build_names = cursor.fetchone()
            sql_price="SELECT cf.price, c.price, cpc.price, cpu.price, gpu.price, ih.price, mem.price, mot.price, pow.price" \
            " FROM " \
            "builds b INNER JOIN case_fans cf ON b.case_fan_id=cf.id " \
            "INNER JOIN cases c ON b.case_id=c.id " \
            "INNER JOIN cpucoolers cpc ON b.cpucooler_id=cpc.id " \
            "INNER JOIN cpus cpu ON b.cpu_id=cpu.id " \
            "INNER JOIN gpus gpu ON b.gpu_id=gpu.id " \
            "INNER JOIN internalharddrives ih ON b.internalharddrive_id=ih.id " \
            "INNER JOIN memory mem ON b.memory_id=mem.id " \
            "INNER JOIN motherboards mot ON b.motherboard_id=mot.id " \
            "INNER JOIN powersupplies pow ON b.powersupply_id=pow.id " \
            "WHERE b.user_id = %s AND b.build_id = %s "
            cursor.execute(sql_price, (user_id, build_id))
            build_prices = cursor.fetchone()
    except Exception as e:
        print("Login DB error:", e)
        return render_template('login.html', error="Internal error. Try again later.")
    finally:
            if conn:
                conn.close()

    
    return render_template('my_build.html',build_names=build_names, build_prices=build_prices)
