from flask import Flask, render_template, redirect, request, session, flash, get_flashed_messages, url_for, jsonify
from flask_bcrypt import Bcrypt
import pymysql
import os
import json


app=Flask(__name__)
bcrypt = Bcrypt(app)
app.secret_key = os.getenv('SECRET_KEY')


#This function is used to connect to the database with the user_manager account
#os.getenv pulls the environment variables from Render so that they are never hard coded
def get_db_connection_credential():
    return pymysql.connect(
        host=os.getenv('db_host'),
        user=os.getenv('db_admin'),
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
    #Users shouldn't be able to access register if they're signed in
    if 'username' in session:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        #Pulls the username and password the user used to create an account
        username = request.form.get('username')
        password = request.form.get('password')

        #If the user did not input username or password, prompt them to do so.
        if not username or not password:
            #flash inputs a message to display on the HTML page when there is an issue
            flash("Please fill out all fields.")
            return redirect(url_for('register'))
        
        #Check if the users password is strong
        elif (not check_password_strength(password)):
            flash("Create a strong password. Passwords on MyPCBuilder must be at least " \
            "8 characters long, contain one special character, one number, one uppercase letter, and one lowercase letter.")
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

def check_password_strength(password):
    special_characters = "!@#%&^*+?,<>"
    if len(password) < 8:
        return False

    #These check to make sure that one of each requirement is included in the password
    upper = any(c.isupper() for c in password)
    lower = any(c.islower() for c in password)
    digit = any(c.isdigit() for c in password)
    special = any(c in special_characters for c in password)

    #As long as all checks pass, the True is returned and the password is somewhat strong
    if (upper and lower and digit and special):
        return True
    
    return False



#handles when users click "sign in" button
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'username' in session:
        return redirect(url_for('home'))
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
            #checks if user is banned
            if user['banned']:
                flash("Your account has been banned.")
                return redirect(url_for('login'))

            #Checks if the users attempted password matches the password hash in the database when encrypted with the same exact salt
            if bcrypt.check_password_hash(user['password_hash'], password):
                #if it does, create a new session using the users username, which is unique
                session['username'] = user['username']
                session['is_admin'] = user['admin']
                session['session_version'] = user['session_version']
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
    session.pop('is_admin', None)
    return redirect("/")


@app.route("/parts")
def parts():
    return render_template("/parts.html")

@app.route('/admin_dashboard')
def admin_dashboard():
    #Make sure user is an admin
    if not session.get('is_admin'):
        flash("Access denied.")
        return redirect(url_for('home'))
    return render_template('admin_dashboard.html')

@app.route('/admin_dashboard/admin_users')
def admin_users():
    # Check for admin access
    if not session.get('is_admin'):
        flash("Access denied.")
        return redirect(url_for('home'))

    try:
        conn = get_db_connection_search()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT id, username, banned, admin FROM app_users")
        users = cursor.fetchall()
    except Exception as e:
        print("[ERROR] Fetching users:", e)
        users = []
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return render_template('admin_users.html', users=users)

@app.route('/admin_dashboard/toggle_ban/<int:user_id>', methods=['POST'])
def toggle_ban(user_id):
    conn = get_db_connection_credential()
    with conn.cursor() as cursor:
        cursor.execute("UPDATE app_users SET banned = NOT banned, session_version = session_version + 1 WHERE id = %s", (user_id,))
        cursor.execute("DELETE FROM feed_posts WHERE user_id = %s", (user_id,))
        cursor.execute("DELETE FROM comments WHERE user_id = %s", (user_id))
        conn.commit()
    conn.close()
    return redirect(url_for('admin_users'))

@app.route('/admin_dashboard/toggle_admin/<int:user_id>', methods=['POST'])
def toggle_admin(user_id):
    conn = get_db_connection_credential()
    with conn.cursor() as cursor:
        cursor.execute("UPDATE app_users SET admin = NOT admin, session_version = session_version + 1 WHERE id = %s", (user_id,))
        conn.commit()
    conn.close()
    return redirect(url_for('admin_users'))

@app.route('/admin_part_submissions')
def admin_part_submissions():
    if 'username' not in session or not session.get('is_admin', False):
        flash("You must be an admin to view this page.")
        return redirect('/login')

    conn = get_db_connection_search()
    cursor = conn.cursor()

    pending_parts = []
    pending_tables = [
        'pending_cpus',
        'pending_gpus',
        'pending_motherboards',
        'pending_powersupplies',
        'pending_cases',
        'pending_memory',
        'pending_storages'
    ]

    for table in pending_tables:
        try:
            cursor.execute(f"""
                SELECT p.*, u.username AS submitted_by, '{table.replace("pending_", "").capitalize()}' AS category, '{table}' AS source_table
                FROM {table} p
                JOIN app_users u ON p.user_id = u.id
                WHERE p.status='pending'
            """)
            rows = cursor.fetchall()
            pending_parts.extend(rows)
        except Exception as e:
            print(f"[DEBUG] Could not fetch from {table}: {e}")

    conn.close()
    return render_template('admin_part_submissions.html', pending_parts=pending_parts)

@app.route("/check_session")
def check_session():
    return jsonify({ 
        "signed_in": "username" in session,
        "is_admin": session.get('is_admin', False)
        })

##Route for deleting parts
@app.route('/delete_part', methods=['POST'])
def delete_part():
    """Admin-only endpoint to delete a part from the database"""
    
    # Check admin access (same pattern as your other admin routes)
    if not session.get('is_admin'):
        return jsonify({"success": False, "message": "Admin access required"}), 403
    
    # Get part details from request
    data = request.get_json()
    part_id = data.get('part_id')
    category = data.get('category')
    
    if not part_id or not category:
        return jsonify({"success": False, "message": "Missing part_id or category"}), 400
    
    # Validate category to prevent SQL injection
    valid_categories = [
        'case_fans', 'cases', 'cpucoolers', 'cpus', 'gpus',
        'internalharddrives', 'memory', 'motherboards', 'powersupplies'
    ]
    
    if category not in valid_categories:
        return jsonify({"success": False, "message": "Invalid category"}), 400
    
    conn = None
    try:
        conn = get_db_connection_credential()
        with conn.cursor() as cursor:
            # Delete the part from the appropriate table
            sql = f"DELETE FROM {category} WHERE id = %s"
            cursor.execute(sql, (part_id,))
            conn.commit()
            
            if cursor.rowcount == 0:
                return jsonify({"success": False, "message": "Part not found"}), 404
            
            return jsonify({"success": True, "message": "Part deleted successfully"}), 200
            
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"[ERROR] Deleting part: {e}")
        return jsonify({"success": False, "message": "Database error occurred"}), 500
    
    finally:
        if conn:
            conn.close()

## HANDLES SAVING BUILDS MADE ON PARTS PAGE
@app.route('/save_build', methods=['POST'])
def save_build():
    if 'username' not in session:
        return jsonify({"success": False, "message": "You must be logged in to save builds."}), 403
    
    data = request.get_json()
    if not data:
        return jsonify({"success": False, "message": "No build data found"}), 400
    
    build_name = data.get("build_name")
    overwrite_id = data.get("overwrite_id")
    build_data = data.get("build_data", {})

    if not build_name:
        return jsonify({"success": False, "message": "Build name is required"}), 400
    
    username = session["username"]
    cred_conn = get_db_connection_credential()
    build_conn = get_db_connection_search()
    
    try:
        with cred_conn.cursor() as cred_cursor:
            cred_cursor.execute("SELECT id FROM app_users WHERE username = %s", (username,))
            user = cred_cursor.fetchone()
            if not user:
                return jsonify({"success": False, "message": "User not found."}), 404
            
            user_id = user["id"]
        with build_conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS count FROM builds WHERE user_id = %s", (user_id,))
            count = cursor.fetchone()["count"]
            if count >= 3 and not overwrite_id:
                return jsonify({"success": False, "message": "All 3 build slots are full. Choose one to overwrite",
                                 "require_overwrite": True}), 200
            
            single_qty_columns = ["case_id", "cpucooler_id", "cpu_id", "gpu_id", "motherboard_id", "powersupply_id"]
            json_columns = ["memory_id", "internalharddrive_id", "case_fan_id"]
            build_insert = {k: build_data.get(k) for k in single_qty_columns}

            for key in json_columns:
                val = build_data.get(key)
                if isinstance(val, dict):
                    build_insert[key] = json.dumps(val)
                
                else:
                    build_insert[key] = val

            if overwrite_id:
                cursor.execute("""
                                SELECT build_id
                                FROM builds
                                WHERE user_id = %s AND build_number = %s
                                """, (user_id, overwrite_id))
                existing = cursor.fetchone()

                if existing:
                    old_build_id = existing["build_id"]

                    cursor.execute("""
                                   DELETE FROM feed_posts
                                   WHERE user_id = %s AND build_id = %s
                                   """, (user_id, old_build_id))
                    

                sql = f"""
                        UPDATE builds
                        SET build_name = %s, {', '.join(f'{k} = %s' for k in build_insert.keys())}
                        WHERE user_id = %s AND build_number = %s
                        """
                
                id_params = [build_name] + list(build_insert.values()) + [user_id, overwrite_id]
                cursor.execute(sql, id_params)
                build_conn.commit()
                return jsonify({"success": True, "message": "Build overwritten successfully."}), 200
            
            cursor.execute("""
                SELECT build_number FROM builds
                WHERE user_id = %s
                ORDER BY build_number
            """, (user_id,))
            existing_nums = [row["build_number"] for row in cursor.fetchall()]


            for slot in (1, 2, 3):
                if slot not in existing_nums:
                    next_build_num = slot
                    break
            sql = f"""
                INSERT into builds (
                user_id, build_number, build_name, {', '.join(build_insert.keys())})
                VALUES (%s, %s, %s, {', '.join(['%s'] * len(build_insert))})
            """
            cursor.execute(sql, [user_id, next_build_num, build_name] + list(build_insert.values()))

        build_conn.commit()
        return jsonify({"success": True, "message": "Build saved successfully."}), 200
        
    except Exception as e:
        print("[Error] Saving build:", e)
        return jsonify({"success": False, "message": "Error saving build"}), 500
    
    finally:
        if cred_conn:
            cred_conn.close()
        if build_conn:
            build_conn.close()

@app.route('/admin_dashboard/approve_submission/<table>/<int:part_id>', methods=['POST'])
def approve_submission(table, part_id):
    if not session.get('is_admin'):
        flash("Access denied.")
        return redirect(url_for('home'))

    conn = get_db_connection_credential()
    cursor = conn.cursor(pymysql.cursors.DictCursor)

    try:
        # Get the part info
        cursor.execute(f"SELECT * FROM {table} WHERE id = %s", (part_id,))
        part = cursor.fetchone()
        if not part:
            flash("Submission not found.")
            return redirect(url_for('admin_part_submissions'))

        # Build target table name (strip "pending_")
        real_table = table.replace("pending_", "")

        # Remove fields that shouldn't be inserted into real table
        part.pop('id', None)
        part.pop('status', None)
        part.pop('user_id', None)

        # Insert into real table
        columns = ', '.join(part.keys())
        placeholders = ', '.join(['%s'] * len(part))
        sql = f"INSERT INTO {real_table} ({columns}) VALUES ({placeholders})"
        cursor.execute(sql, tuple(part.values()))

        # Mark submission as approved
        cursor.execute(f"UPDATE {table} SET status = 'approved' WHERE id = %s", (part_id,))

        conn.commit()
        flash("Submission approved and added to main database.")
    except Exception as e:
        print("[ERROR] Approving submission:", e)
        flash("Error approving submission.")
    finally:
        conn.close()

    return redirect(url_for('admin_part_submissions'))

@app.route('/admin_dashboard/deny_submission/<table>/<int:part_id>', methods=['POST'])
def deny_submission(table, part_id):
    if not session.get('is_admin'):
        flash("Access denied.")
        return redirect(url_for('home'))

    conn = get_db_connection_credential()
    with conn.cursor() as cursor:
        cursor.execute(f"UPDATE {table} SET status = 'denied' WHERE id = %s", (part_id,))
        conn.commit()
    conn.close()

    flash("Submission denied.")
    return redirect(url_for('admin_part_submissions'))

@app.route('/admin_dashboard/admin_add_part', methods=['GET', 'POST'])
def admin_add_part():
    if 'username' not in session or not session.get('is_admin', False):
        flash("You must be an admin to view this page.")
        return redirect('/login')

    part_fields = {
        "case_fans": ["name", "price", "size", "color", "rpm_min", "rpm_max",
                      "airflow_min", "airflow_max", "noise_min", "noise_max", "pwm"],
        "cases": ["name", "price", "type", "color", "psu", "side_panel",
                  "external_volume", "internal_35_bays"],
        "cpucoolers": ["name", "price", "rpm_min", "rpm_max", "noise_level",
                       "color", "size"],
        "cpus": ["name", "price", "core_count", "core_clock", "boost_clock",
                 "microarchitecture", "tdp", "graphics"],
        "gpus": ["name", "price", "chipset", "memory", "core_clock", "boost_clock",
                 "color", "length"],
        "internalharddrives": ["name", "price", "capacity", "price_per_gb", "type",
                               "cache", "form_factor", "interface"],
        "memory": ["name", "price", "speed_type", "speed_value", "modules_count",
                   "modules_size", "price_per_gb", "color", "first_word_latency",
                   "cas_latency"],
        "motherboards": ["name", "price", "socket", "form_factor", "max_memory",
                         "memory_slots", "color"],
        "powersupplies": ["name", "price", "type", "efficiency", "wattage",
                          "modular", "color"]
    }

    if request.method == 'POST':
        part_type = request.form.get('part_type')
        if part_type not in part_fields:
            flash("Invalid part type selected.")
            return redirect(url_for('admin_add_part'))

        conn = get_db_connection_credential()
        try:
            field_values = [request.form.get(field) for field in part_fields[part_type]]
            columns = ', '.join(f'`{col}`' for col in part_fields[part_type])
            placeholders = ', '.join(['%s'] * len(part_fields[part_type]))
            sql = f"INSERT INTO {part_type} ({columns}) VALUES ({placeholders})"

            with conn.cursor() as cursor:
                cursor.execute(sql, field_values)
                conn.commit()

            flash(f"{part_type} successfully added to the database.")
            return redirect(url_for('admin_add_part'))
        except Exception as e:
            print("[ERROR] Admin add part:", e)
            flash("An error occurred while adding the part. Check console for details.")
        finally:
            conn.close()

    return render_template('admin_add_part.html', part_fields=part_fields)

@app.route('/submit_part', methods=['GET', 'POST'])
def submit_part():
    # Require sign-in
    if 'username' not in session:
        session.pop('_flashes',None) #clears other flashs
        flash("You must be signed in to submit a part.")
        return redirect('/login')

    user_name = session['username']
    conn = get_db_connection_credential()

    # Define valid fields for each part type
    part_fields = {
        "case_fans": ["name", "price", "size", "color", "rpm_min", "rpm_max",
                      "airflow_min", "airflow_max", "noise_min", "noise_max", "pwm"],
        "cases": ["name", "price", "type", "color", "psu", "side_panel",
                  "external_volume", "internal_35_bays"],
        "cpucoolers": ["name", "price", "rpm_min", "rpm_max", "noise_level",
                       "color", "size"],
        "cpus": ["name", "price", "core_count", "core_clock", "boost_clock",
                 "microarchitecture", "tdp", "graphics"],
        "gpus": ["name", "price", "chipset", "memory", "core_clock", "boost_clock",
                 "color", "length"],
        "internalharddrives": ["name", "price", "capacity", "price_per_gb", "type",
                               "cache", "form_factor", "interface"],
        "memory": ["name", "price", "speed_type", "speed_value", "modules_count",
                   "modules_size", "price_per_gb", "color", "first_word_latency",
                   "cas_latency"],
        "motherboards": ["name", "price", "socket", "form_factor", "max_memory",
                         "memory_slots", "color"],
        "powersupplies": ["name", "price", "type", "efficiency", "wattage",
                          "modular", "color"]
    }

    if request.method == 'POST':
        part_type = request.form.get('part_type')

        if part_type not in part_fields:
            flash("Invalid part type selected.")
            conn.close()
            return redirect('/submit_part')

        try:
            # Get the user's ID from app_users
            with conn.cursor() as cursor:
                cursor.execute("SELECT id FROM app_users WHERE username = %s", (user_name,))
                result = cursor.fetchone()

                if not result:
                    flash("User not found in database.")
                    conn.close()
                    return redirect('/login')

                if isinstance(result, dict):
                    user_id = result.get("id")
                else:
                    user_id = result[0]

            # Collect all field values from form
            field_values = [request.form.get(field) for field in part_fields[part_type]]

            # Build SQL safely
            placeholders = ', '.join(['%s'] * len(part_fields[part_type]))
            columns = ', '.join(f'`{col}`' for col in part_fields[part_type])
            sql = f"""
                INSERT INTO pending_{part_type} (user_id, {columns})
                VALUES (%s, {placeholders})
            """

            print("Running SQL:", sql)
            print("With values:", [user_id] + field_values)

            with conn.cursor() as cursor:
                cursor.execute(sql, [user_id] + field_values)
                conn.commit()

            flash("Your submission has been sent for review!")
            return redirect('/submit_part')

        except Exception as e:
            import traceback
            print("[ERROR] Submission error:")
            traceback.print_exc()
            flash("There was an internal error submitting your part. Please try again later")

        finally:
            conn.close()

    # Render page for GET requests
    return render_template('submit_part.html', part_fields=part_fields)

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
    page = int(request.args.get("page", 1))
    page = max(1, min(page, 20))  # cap at 20 pages
    RESULTS_PER_PAGE = 15

    print(f"[DEBUG] Search query: '{q}', Category: '{category}'")

    if q == "":
        return jsonify({
        "results": [],
        "page": 1,
        "total_results": 0,
        "total_pages": 1
    })

    if len(q) > 200:
        return jsonify([]), 400

    #search for mysql database
    table_configs = {
        "gpus": {"name_col": "name", "extra_cols": ["chipset", "memory", "core_clock"]},
        "cpus": {"name_col": "name", "extra_cols": ["core_count", "core_clock", "microarchitecture"]},
        "motherboards": {"name_col": "name", "extra_cols": ["socket", "form_factor", "memory_slots"]},
        "memory": {"name_col": "name", "extra_cols": ["speed_value", "modules_size", "speed_type", "modules_count"]},
        "powersupplies": {"name_col": "name", "extra_cols": ["wattage", "efficiency", "type"]},
        "cases": {"name_col": "name", "extra_cols": ["type"]},
        "cpucoolers": {"name_col": "name", "extra_cols": ["size", "rpm_min", "rpm_max"]},
        "case_fans": {"name_col": "name", "extra_cols": ["size", "rpm_min", "rpm_max"]},
        "internalharddrives": {"name_col": "name", "extra_cols": ["type", "capacity", "interface"]},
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
            extra_cols = config["extra_cols"]
            all_search_cols = [name_col] + extra_cols

            
            conditions = " AND ".join([
                "(" + "OR " .join([f"REPLACE(LOWER({col}), ' ', '') LIKE %s"
                                   for col in all_search_cols]) + ")" for _ in terms
            ])

            select_extra_cols = ", ".join(extra_cols)
            if select_extra_cols:
                select_extra_cols = ", " + select_extra_cols 

            sql = f"""
            SELECT id, {name_col} AS name, price{select_extra_cols}, '{table}' AS category
            FROM {table}
            WHERE {conditions}
            """

            like_terms = [f"%{term.replace(' ', '')}%" for term in terms for _ in all_search_cols]
            cursor.execute(sql, like_terms)
            rows = cursor.fetchall()

          
            for row in rows:
                for col in extra_cols:
                    row.setdefault(col, None)

            all_results.extend(rows)

        print(f"[DEBUG] Found {len(all_results)} total results for '{q}'")

    except Exception as e:
        print(f"[ERROR] Database error during search: {e}")
        return jsonify([]), 500

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()


    
    start = (page - 1) * RESULTS_PER_PAGE
    end = start + RESULTS_PER_PAGE
    paged_results = all_results[start:end]

    total_pages = min(20, (len(all_results) + RESULTS_PER_PAGE - 1) // RESULTS_PER_PAGE)

    return jsonify({
        "results": paged_results,
        "page": page,
        "total_results": len(all_results),
        "total_pages": total_pages
    })


@app.route('/feed')
def feed():
    conn = None
    cursor = None
    posts = []

    try:
        conn = get_db_connection_search()
        cursor = conn.cursor()
        
        cursor.execute("""
                       SELECT
                        f.post_id,
                        f.caption,
                        f.created_at,
                        u.username,
                        b.build_name,
                        b.internalharddrive_id, b.memory_id, b.case_fan_id,
                        c.name AS case_name, c.type AS case_type,
                        m.name AS motherboard_name, m.socket AS motherboard_socket,
                        cpu.name AS cpu_name, cpu.core_count AS cpu_cores, cpu.core_clock AS core_clock,
                        cooler.name AS cpucooler_name, cooler.size AS cpucooler_size,
                        gpu.name AS gpu_name, gpu.chipset AS gpu_chipset, gpu.memory AS gpu_memory,
                        psu.name AS psu_name, psu.wattage AS psu_wattage
                        FROM feed_posts f
                        JOIN app_users u ON f.user_id = u.id
                        JOIN builds b ON f.build_id = b.build_id
                        LEFT JOIN cases c ON b.case_id = c.id
                        LEFT JOIN motherboards m ON b.motherboard_id = m.id
                        LEFT JOIN cpus cpu ON b.cpu_id = cpu.id
                        LEFT JOIN cpucoolers cooler ON b.cpucooler_id = cooler.id
                        LEFT JOIN gpus gpu ON b.gpu_id = gpu.id
                        LEFT JOIN powersupplies psu ON b.powersupply_id = psu.id
                        ORDER BY f.created_at DESC
                        """)
        feed_rows = cursor.fetchall()

        for row in feed_rows:
            post = dict(row)
            for col, table, list_key in [
                ("memory_id", "memory", "memory_list"),
                ("internalharddrive_id", "internalharddrives", "hdd_list"),
                ("case_fan_id", "case_fans", "fan_list")
            ]:
                raw = post.get(col)
                post[list_key] = []
                if raw:
                    try:
                        ids = raw if isinstance(raw, dict) else json.loads(raw)
                        for pid_str, qty in ids.items():
                            pid = int(pid_str)
                            qty = int(qty)
                            cursor.execute(f"SELECT * FROM {table} WHERE id = %s", (pid,))
                            row_data = cursor.fetchone()
                            if row_data:
                                row_dict = dict(row_data)
                                row_dict["quantity"] = qty
                                post[list_key].append(row_dict)
                    except Exception as e:
                        print(f"[ERROR] Failed to expand {col}: {e}")

            cursor.execute(
                "SELECT COUNT(*) AS c FROM likes WHERE post_id=%s",
                (post["post_id"],)
            )
            post["like_count"] = cursor.fetchone()["c"]
            cursor.execute(
                "SELECT COUNT(*) AS c FROM comments WHERE post_id=%s",
                (post["post_id"],)
            )
            post["comment_count"] = cursor.fetchone()["c"]

            if "username" in session:
                cursor.execute(
                    "SELECT 1 FROM likes WHERE post_id=%s AND user_id=(SELECT id FROM app_users WHERE username=%s)",
                    (post["post_id"], session["username"])
                )
                post["user_liked"] = cursor.fetchone() is not None
            else:
                post["user_liked"] = False

            posts.append(post)

    except Exception as e:
        print(f"[ERROR] Failed to fetch feed posts: {e}")
        posts = []

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return render_template('feed.html', posts=posts)

@app.route('/toggle_like/<int:post_id>', methods=['POST'])
def toggle_like(post_id):
    if 'username' not in session:
        return jsonify({"success": False, "message": "Not logged in"}), 403

    conn = get_db_connection_credential()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT id FROM app_users WHERE username=%s", (session["username"],))
        user = cursor.fetchone()
        if not user:
            return jsonify({"success": False}), 403

        user_id = user["id"]

        cursor.execute(
            "SELECT like_id FROM likes WHERE post_id=%s AND user_id=%s",
            (post_id, user_id)
        )
        existing = cursor.fetchone()

        if existing:
            cursor.execute("DELETE FROM likes WHERE like_id=%s", (existing["like_id"],))
            liked = False
        else:
            cursor.execute(
                "INSERT INTO likes (post_id, user_id) VALUES (%s, %s)",
                (post_id, user_id)
            )
            liked = True

        # get updated like count
        cursor.execute("SELECT COUNT(*) AS c FROM likes WHERE post_id=%s", (post_id,))
        count = cursor.fetchone()["c"]

        conn.commit()

        return jsonify({
            "success": True,
            "liked": liked,
            "likes": count
        })

    except Exception as e:
        print("[ERROR] toggle_like:", e)
        return jsonify({"success": False}), 500

    finally:
        cursor.close()
        conn.close()
        

@app.route("/get_comments/<int:post_id>")
def get_comments(post_id):
    conn = get_db_connection_search()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.id, c.comment_text, c.created_at, u.username
        FROM comments c
        JOIN app_users u ON c.user_id = u.id
        WHERE c.post_id=%s
        ORDER BY c.created_at ASC
    """, (post_id,))
    comments = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify([dict(r) for r in comments])

@app.route("/add_comment/<int:post_id>", methods=["POST"])
def add_comment(post_id):
    if "username" not in session:
        return jsonify({"success": False, "message": "Not logged in"}), 403

    data = request.get_json()
    content = data.get("content", "").strip()
    if not content:
        return jsonify({"success": False, "message": "Empty comment"}), 400

    conn = get_db_connection_credential()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM app_users WHERE username=%s", (session["username"],))
    user = cursor.fetchone()

    cursor.execute(
        "INSERT INTO comments (post_id, user_id, comment_text) VALUES (%s, %s, %s)",
        (post_id, user["id"], content)
    )
    conn.commit()

    cursor.execute(
        "SELECT COUNT(*) AS c FROM comments WHERE post_id=%s",
        (post_id,)
    )
    count = cursor.fetchone()["c"]

    cursor.close()
    conn.close()

    return jsonify({
            "success": True,
            "comments": count
        })

@app.route("/delete_comment/<int:comment_id>", methods=["POST"])
def delete_comment(comment_id):
    username = session.get("username")
    is_admin = session.get("is_admin", False)

    if not username:
        return jsonify({"success": False}), 403

    conn = get_db_connection_credential()
    cursor = conn.cursor()

    try:
        # Fetch owner of the comment
        cursor.execute("""
            SELECT c.user_id, u.username 
            FROM comments c 
            JOIN app_users u ON c.user_id = u.id 
            WHERE c.id = %s
        """, (comment_id,))
        comment = cursor.fetchone()

        if not comment:
            return jsonify({"success": False}), 404

        comment_owner = comment["username"]
        if not is_admin and comment_owner != username:
            return jsonify({"success": False}), 403

        cursor.execute("SELECT post_id, user_id FROM comments WHERE id=%s", (comment_id,))
        comment = cursor.fetchone()

        post_id = comment["post_id"]

        cursor.execute("DELETE FROM comments WHERE id=%s", (comment_id,))
        conn.commit()

        cursor.execute("SELECT COUNT(*) AS c FROM comments WHERE post_id=%s", (post_id,))
        new_count = cursor.fetchone()["c"]

        return jsonify({"success": True, "count": new_count})


    finally:
        cursor.close()
        conn.close()

@app.route("/copy_build/<int:post_id>", methods=["POST"])
def copy_build(post_id):
    if "username" not in session:
        return jsonify({"success": False, "message": "Not logged in"}), 403

    # Two DBs: user creds + build DB
    cred_conn = get_db_connection_credential()
    build_conn = get_db_connection_search()

    try:
        # Lookup user ID
        with cred_conn.cursor() as cred_cursor:
            cred_cursor.execute("SELECT id FROM app_users WHERE username=%s", (session["username"],))
            row = cred_cursor.fetchone()
            if not row:
                return jsonify({"success": False, "message": "User not found"}), 403
            user_id = row["id"]

        with build_conn.cursor() as cursor:

            # Fetch the original build_id from feed_posts
            cursor.execute("SELECT build_id FROM feed_posts WHERE post_id=%s", (post_id,))
            src = cursor.fetchone()
            if not src:
                return jsonify({"success": False, "message": "Post not found"}), 404

            source_build_id = src["build_id"]

            # Count existing builds for slot behavior
            cursor.execute("SELECT COUNT(*) AS count FROM builds WHERE user_id=%s", (user_id,))
            count = cursor.fetchone()["count"]

            # If full → ask frontend to show slot overwrite menu
            if count >= 3 and not request.json.get("overwrite_slot"):
                return jsonify({
                    "success": False,
                    "require_overwrite": True,
                    "message": "All 3 slots full. Choose a slot to overwrite."
                }), 200

            overwrite_slot = request.json.get("overwrite_slot")

            # If overwriting a specific slot
            if overwrite_slot:
                cursor.execute("""
                    SELECT build_id FROM builds
                    WHERE user_id=%s AND build_number=%s
                """, (user_id, overwrite_slot))
                row = cursor.fetchone()

                if row:
                    old_build_id = row["build_id"]

                    # Remove post references for replaced build
                    cursor.execute("""
                        DELETE FROM feed_posts
                        WHERE user_id=%s AND build_id=%s
                    """, (user_id, old_build_id))

                # Overwrite: update existing record using source build
                cursor.execute(f"""
                    UPDATE builds b
                    JOIN builds src ON src.build_id = %s
                    SET 
                        b.build_name = CONCAT(src.build_name, ' (Copy)'),
                        b.case_id = src.case_id,
                        b.cpucooler_id = src.cpucooler_id,
                        b.cpu_id = src.cpu_id,
                        b.gpu_id = src.gpu_id,
                        b.motherboard_id = src.motherboard_id,
                        b.powersupply_id = src.powersupply_id,
                        b.memory_id = src.memory_id,
                        b.internalharddrive_id = src.internalharddrive_id,
                        b.case_fan_id = src.case_fan_id
                    WHERE b.user_id=%s AND b.build_number=%s
                """, (source_build_id, user_id, overwrite_slot))

                build_conn.commit()
                return jsonify({"success": True, "message": "Build copied into overwritten slot."}), 200

            # Else: inserting a new build into next available slot
            cursor.execute("""
                SELECT build_number FROM builds
                WHERE user_id=%s
                ORDER BY build_number
            """, (user_id,))
            existing = [r["build_number"] for r in cursor.fetchall()]
            next_slot = next(s for s in (1, 2, 3) if s not in existing)

            # Actual duplication with RETURNING new build_id
            cursor.execute(f"""
                INSERT INTO builds (
                    user_id, build_number, build_name, 
                    case_id, cpucooler_id, cpu_id, gpu_id, motherboard_id,
                    powersupply_id, memory_id, internalharddrive_id, case_fan_id
                )
                SELECT
                    %s, %s, CONCAT(build_name, ' (Copy)'),
                    case_id, cpucooler_id, cpu_id, gpu_id, motherboard_id,
                    powersupply_id, memory_id, internalharddrive_id, case_fan_id
                FROM builds
                WHERE build_id = %s
            """, (user_id, next_slot, source_build_id))

            cursor.execute("SELECT LAST_INSERT_ID() AS id")
            new_id = cursor.fetchone()["id"]

            build_conn.commit()
            return jsonify({"success": True, "new_build_id": new_id})

    except Exception as e:
        print("\n[COPY BUILD ERROR]\n", e, "\n")
        return jsonify({"success": False, "message": "Server error"}), 500

    finally:
        cred_conn.close()
        build_conn.close()




@app.route("/delete_post/<int:post_id>", methods=["POST"])
def delete_post(post_id):
    username = session.get("username")
    is_admin = session.get("is_admin", False)

    if not username:
        return jsonify({"success": False}), 403

    conn = get_db_connection_credential()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT user_id, (SELECT username FROM app_users WHERE id=user_id) AS owner
            FROM feed_posts WHERE post_id=%s
        """, (post_id,))

        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False}), 404

        owner = row["owner"]

        if not is_admin and owner != username:
            return jsonify({"success": False}), 403

        cursor.execute("DELETE FROM feed_posts WHERE post_id=%s", (post_id,))
        conn.commit()

        return jsonify({"success": True})

    finally:
        cursor.close()
        conn.close()


@app.route('/my_build')
def my_build():
    if 'username' not in session:
        flash("You must be signed in to view your builds.")
        return redirect('/login')
    
    user_name = session['username']
    build_number = request.args.get('build_number')

    if not build_number:
        return redirect(url_for('my_build', build_number=1))
    conn_cred = None
    conn_search = None
    build_data = {}
    total_price = 0
    
    try:
        conn_cred = get_db_connection_credential()
        with conn_cred.cursor() as cursor:
            sql_user_id = "SELECT id FROM app_users WHERE username = %s"
            cursor.execute(sql_user_id, (user_name,))
            user_result = cursor.fetchone()
            user_id = user_result['id']
        
        conn_search = get_db_connection_search()
        with conn_search.cursor() as cursor:
            sql_build = """
            SELECT 
                b.build_name,
                b.internalharddrive_id,
                b.memory_id,
                b.case_fan_id,
                b.powersupply_id,
                b.case_id, c.name AS case_name, c.price AS case_price,
                b.cpucooler_id, cpc.name AS cpucooler_name, cpc.price AS cpucooler_price,
                b.cpu_id, cpu.name AS cpu_name, cpu.price AS cpu_price,
                b.gpu_id, gpu.name AS gpu_name, gpu.price AS gpu_price,
                b.motherboard_id, mot.name AS motherboard_name, mot.price AS motherboard_price,
                pow.name AS powersupply_name, pow.price AS powersupply_price
            FROM builds b 
            LEFT JOIN cases c ON b.case_id = c.id 
            LEFT JOIN cpucoolers cpc ON b.cpucooler_id = cpc.id 
            LEFT JOIN cpus cpu ON b.cpu_id = cpu.id 
            LEFT JOIN gpus gpu ON b.gpu_id = gpu.id 
            LEFT JOIN motherboards mot ON b.motherboard_id = mot.id 
            LEFT JOIN powersupplies pow ON b.powersupply_id = pow.id 
            WHERE b.user_id = %s AND b.build_number = %s
            """
            cursor.execute(sql_build, (user_id, build_number))
            build_data = cursor.fetchone() or {}
            
            if not build_data:
                build_data = {}
            else:
                json_columns = [
                    ("internalharddrive_id", "internalharddrive", "internalharddrives"),
                    ("memory_id", "memory", "memory"),
                    ("case_fan_id", "case_fan", "case_fans")
                ]

                def num(x):
                    try:
                        return float(x or 0)
                    except Exception:
                        return 0.0

                single_parts_total = (
                    num(build_data.get("case_price")) +
                    num(build_data.get("cpucooler_price")) +
                    num(build_data.get("cpu_price")) +
                    num(build_data.get("gpu_price")) +
                    num(build_data.get("motherboard_price")) +
                    num(build_data.get("powersupply_price"))
                )

                json_aggregate_total = 0.0

                for col_name, short_name, table in json_columns:
                    raw = build_data.get(col_name)
                    list_key = f"{short_name}_list"
                    total_key = f"{short_name}_total"
                    build_data[list_key] = []
                    build_data[total_key] = 0.0

                    if raw:
                        try:
                            ids = raw if isinstance(raw, dict) else json.loads(raw)
                            subtotal = 0.0

                            for pid_str, qty in ids.items():
                                pid = int(pid_str)
                                q = int(qty)

                                cursor.execute(f"SELECT name, price FROM {table} WHERE id = %s", (pid,))
                                row = cursor.fetchone()

                                if row:
                                    unit_price = num(row.get("price"))
                                    part_total = unit_price * q

                                    build_data[list_key].append({
                                        "id": pid,
                                        "name": row.get("name"),
                                        "quantity": q,
                                        "unit_price": unit_price,
                                        "subtotal": part_total
                                    })

                                    subtotal += part_total

                            build_data[total_key] = round(subtotal, 2)
                            json_aggregate_total += subtotal

                        except Exception as e:
                            print(f"JSON parse error for {col_name}: {e}")
                            build_data[list_key] = []
                            build_data[total_key] = 0.0

                build_data["grand_total"] = round(single_parts_total + json_aggregate_total, 2)

    except Exception as e:
        print("Build fetch error:", e)

    finally:
        if conn_cred:
            conn_cred.close()
        if conn_search:
            conn_search.close()

    return render_template(
        'my_build.html',
        build_data=build_data,
        current_build_number=str(build_number)
    )
@app.route('/delete_build', methods=['POST'])
def delete_build():
    if 'username' not in session:
        return redirect('/login')
    
    build_number = request.form.get("build_number")
    username = session['username']
    
    conn_cred = None
    conn_search = None
    
    try:
        conn_cred = get_db_connection_credential()
        with conn_cred.cursor() as cursor:
            cursor.execute("SELECT id FROM app_users WHERE username = %s", (username,))
            row = cursor.fetchone()
            
            if not row:
                return redirect(url_for('my_build', build_number=1))
            
            user_id = row['id']
        
        conn_search = get_db_connection_search()
        with conn_search.cursor() as cursor:
            cursor.execute("""
                SELECT build_id FROM builds 
                WHERE build_number = %s AND user_id = %s
            """, (build_number, user_id))
            
            existing_build = cursor.fetchone()
            
            if not existing_build:
                return redirect(url_for('my_build', build_number=1))
        
        with conn_cred.cursor() as cursor:
            cursor.execute("""
                DELETE FROM builds
                WHERE build_number = %s AND user_id = %s
            """, (build_number, user_id))
            
            conn_cred.commit()
            
        flash(f"Build #{build_number} has been deleted successfully.")
        
    except Exception as e:
        print(f"Error deleting build: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        if conn_cred:
            conn_cred.close()
        if conn_search:
            conn_search.close()
    
    return redirect(url_for('my_build', build_number=1))

@app.route('/post_build_to_feed', methods=['POST'])
def post_build_to_feed():

    user_name = session['username']
    caption = request.form.get('caption', '').strip()
    build_number = request.form.get('build_number')

    if not user_name:
        flash("You must be logged in to post.")
        return redirect('/login')
    if not caption or len(caption) > 100:
        flash("Caption must be between 1 and 100 characters.")
        return redirect(url_for('my_build', build_number = build_number))
    
    cred_conn = None
    search_conn = None

    try:
        cred_conn = get_db_connection_credential()
        with cred_conn.cursor() as cred_cursor:
            
            cred_cursor.execute("SELECT id FROM app_users WHERE username = %s", (user_name,))
            user = cred_cursor.fetchone()

            if not user:
                flash("User not found.")
                return redirect('/login')
            user_id = user['id']
            
            search_conn = get_db_connection_search()
            with search_conn.cursor() as cursor:

                cursor.execute(
                    """SELECT build_id FROM builds WHERE user_id = %s AND build_number = %s""", (user_id, build_number))
                build = cursor.fetchone()
                if not build:
                    flash("That build doesn't exist or doesn't belong to you")
                    return redirect(url_for('my_build', build_number=build_number))
            
                build_id=build['build_id']

                cursor.execute("""
                            SELECT 1 FROM feed_posts 
                            WHERE user_id = %s AND build_id = %s""", (user_id, build_id))
                exists = cursor.fetchone()
                if exists:
                    flash("This build has already been posted to the feed.")
                    return redirect(url_for('my_build', build_id = build))
            
                cursor.execute("""
                               INSERT INTO feed_posts (user_id, build_id, caption, created_at) 
                               VALUES (%s, %s, %s, NOW())""", (user_id, build_id, caption))
                search_conn.commit()

            return redirect(url_for('feed'))
        
    except Exception as e:
        print ("Error posting to feed:", e)
        flash("An error occured while posting your build.")
        return redirect(url_for('my_build', build_number = build_number))
    finally:
        if cred_conn:
            cred_conn.close()
        if search_conn:
            search_conn.close()
            
@app.route('/update_build_name', methods=['POST'])
def update_build_name():
    
    if 'username' not in session:
        return redirect('/login')

    build_number = request.form.get("build_number")
    new_name = request.form.get("new_name", "").strip()
    username = session['username']

    if not new_name:
        flash("Build name cannot be empty.")
        return redirect(url_for('my_build', build_number=build_number))

    conn_cred = None
    conn_search = None
    
    try:
        conn_cred = get_db_connection_credential()
        with conn_cred.cursor() as cursor:
            cursor.execute("SELECT id FROM app_users WHERE username = %s", (username,))
            row = cursor.fetchone()
            
            if not row:
                return redirect(url_for('my_build', build_number=build_number))
            
            user_id = row['id']
        
        conn_search = get_db_connection_search()
        with conn_search.cursor() as cursor:
            sql = """
                SELECT build_id, build_name FROM builds 
                WHERE build_number = %s AND user_id = %s
            """
            
            cursor.execute(sql, (build_number, user_id))
            existing_build = cursor.fetchone()
            
            if not existing_build:
                return redirect(url_for('my_build', build_number=build_number))
        
        with conn_cred.cursor() as cursor:
            sql = """
                UPDATE builds
                SET build_name = %s
                WHERE build_number = %s AND user_id = %s
            """
            
            cursor.execute(sql, (new_name, build_number, user_id))
            conn_cred.commit()
            
    except Exception as e:
        print(f"Error updating build name: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if conn_cred:
            conn_cred.close()
        if conn_search:
            conn_search.close()

    return redirect(url_for('my_build', build_number=build_number))
@app.route('/get_part_details')
def get_part_details():
    part_id = request.args.get('part_id')
    category = request.args.get('category')
    
    if not part_id or not category:
        return jsonify({"success": False, "message": "Missing parameters"}), 400
    
    valid_categories = [
        'case_fans', 'cases', 'cpucoolers', 'cpus', 'gpus',
        'internalharddrives', 'memory', 'motherboards', 'powersupplies'
    ]
    
    if category not in valid_categories:
        return jsonify({"success": False, "message": "Invalid category"}), 400
    
    conn = None
    try:
        conn = get_db_connection_search()
        with conn.cursor() as cursor:
            sql = f"SELECT * FROM {category} WHERE id = %s"
            cursor.execute(sql, (part_id,))
            part = cursor.fetchone()
            
            if not part:
                return jsonify({"success": False, "message": "Part not found"}), 404
            
            return jsonify({
                "success": True,
                "name": part.get('name'),
                "details": dict(part)
            }), 200
            
    except Exception as e:
        print(f"[ERROR] Fetching part details: {e}")
        return jsonify({"success": False, "message": "Database error"}), 500
    
    finally:
        if conn:
            conn.close()
@app.before_request
def verify_session_validity():
    username = session.get('username')
    if not username:
        return

    try:
        conn = get_db_connection_credential()
        with conn.cursor() as cursor:
            cursor.execute("SELECT banned, admin, session_version FROM app_users WHERE username=%s", (username,))
            user = cursor.fetchone()
    finally:
        conn.close()

    if not user:
        session.clear()
        return redirect('/login')

    # Banned → force logout
    if user['banned']:
        session.clear()
        flash("Your account has been banned.")
        return redirect('/login')

    # Session version mismatch forces logout
    if session.get('session_version') != user['session_version']:
        session.clear()
        flash("Your session has been reset. Please log in again.")
        return redirect('/login')

    # Keep session admin flag updated
    session['is_admin'] = user['admin']
