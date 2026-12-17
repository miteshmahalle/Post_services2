from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
import jwt
import datetime
from functools import wraps

# ✅ Import config
import config  

SECRET_KEY = config.SECRET_KEY
bp = Blueprint('auth', __name__)

def get_db_connection():
    return mysql.connector.connect(
    host=config.DB_CONFIG['host'],
    user=config.DB_CONFIG['user'],
    password=config.DB_CONFIG['password'],
    database=config.DB_CONFIG['database'],
    port=config.DB_CONFIG['port']
    )

# ---------------- HELPER: TOKEN REQUIRED ----------------
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        # Get token from header
        if "Authorization" in request.headers:
            auth_header = request.headers["Authorization"]
            if auth_header.startswith("Bearer "):
                token = auth_header.split(" ")[1]

        if not token:
            return jsonify({"error": "Token is missing!"}), 401

        try:
            decoded = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            request.current_user = decoded
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Token has expired!"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid token!"}), 401

        return f(*args, **kwargs)
    return decorated


# ---------------- AUTH DECORATOR ----------------
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None

        if 'Authorization' in request.headers:
            try:
                token = request.headers['Authorization'].split(" ")[1]  # Bearer <token>
            except:
                return jsonify({"error": "Invalid token format"}), 401

        if not token:
            return jsonify({"error": "Token is missing!"}), 401

        try:
            data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
            current_user = {
                "user_id": data["user_id"],
                "branch_id": data["branch_id"],
                "role": data["role"]
            }
        except Exception as e:
            return jsonify({"error": "Token is invalid!", "details": str(e)}), 401

        return f(current_user, *args, **kwargs)
    return decorated



@bp.route('/register', methods=['POST'])
@token_required
def register(current_user):
    data = request.get_json()
    branch_code = data.get('branch_code')
    branch_name = data.get('branch_name')
    manager_name = data.get('manager_name')
    email = data.get('email')
    phone = data.get('phone')
    address = data.get('address')
    pincode = data.get('pincode')
    state = data.get('state')
    username = data.get('username')
    password = data.get('password')

    # ✅ Role-based authorization strictly from token
    creator_role = current_user["role"]
    parent_id = current_user["branch_id"]

    if creator_role == "branch":
        return jsonify({"error": "Branch cannot register a new user"}), 403
    elif creator_role == "division":
        new_level = "branch"
    elif creator_role == "circle":
        new_level = "division"
    else:
        return jsonify({"error": "Unauthorized role"}), 403

    # ✅ Validation
    if not (branch_code and branch_name and username and password):
        return jsonify({"error": "Please fill required fields"}), 400

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    try:
        # ✅ Duplicate checks
        if email:
            cur.execute("SELECT branch_id FROM branches WHERE email = %s", (email,))
            if cur.fetchone():
                return jsonify({"error": "Email already exists"}), 400

        if phone:
            cur.execute("SELECT branch_id FROM branches WHERE phone = %s", (phone,))
            if cur.fetchone():
                return jsonify({"error": "Phone already exists"}), 400

        # ✅ Insert branch (level + parent_id from token only)
        cur.execute("""
            INSERT INTO branches 
            (branch_code, branch_name, level, parent_id, manager_name, email, phone, address, pincode, state)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (branch_code, branch_name, new_level, parent_id, manager_name, email, phone, address, pincode, state))
        branch_id = cur.lastrowid

        # ✅ Insert user with same role as branch/division
        password_hash = generate_password_hash(password)
        cur.execute("""
            INSERT INTO users (branch_id, username, password_hash, role)
            VALUES (%s,%s,%s,%s)
        """, (branch_id, username, password_hash, new_level))

        conn.commit()
        return jsonify({
            "message": f"{new_level.capitalize()} registered successfully",
            "branch_id": branch_id
        }), 201

    except mysql.connector.Error as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()
        conn.close()


# ---------------- LOGIN ----------------
@bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT 
            u.user_id,
            u.role,
            u.branch_id,
            u.username,
            b.branch_name,
            b.branch_code,
            b.manager_name,
            b.email,
            b.phone,
            b.parent_id,
            b.address,
            u.password_hash
        FROM users u
        LEFT JOIN branches b 
            ON u.branch_id = b.branch_id
        WHERE u.username = %s
    """, (username,))
    user = cur.fetchone()

    cur.close()
    conn.close()

    if not user:
        return jsonify({"error": "Invalid credentials"}), 401

    if check_password_hash(user['password_hash'], password):
        payload = {
            'user_id': user['user_id'],
            'username': user['username'],
            'role': user['role'],
            'branch_id': user['branch_id'],
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
        }
        token = jwt.encode(payload, SECRET_KEY, algorithm='HS256')

        return jsonify({
            "message": "Login successful",
            "token": token,
            "user": {
                "user_id": user['user_id'],
                "username": user['username'],
                "role": user['role'],
                "branch_id": user['branch_id'],
                "branch_name": user['branch_name'],
                "branch_code": user['branch_code'],
                "manager_name": user['manager_name'],
                "email": user['email'],
                "phone": user['phone'],
                "parent_id": user['parent_id'],
                "address": user['address']
            }
        }), 200
    else:
        return jsonify({"error": "Invalid credentials"}), 401


# ---------------- LOGOUT ----------------
@bp.route('/logout', methods=['POST'])
def logout():
    return jsonify({"message": "Logged out successfully"}), 200


# ---------------- GET PROFILE ----------------
@bp.route('/profile', methods=['GET'])
@token_required
def get_profile(current_user):   # ✅ must accept current_user
    user_id = current_user['user_id']
    
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    
    try:
        cur.execute("""
            SELECT 
                u.user_id,
                u.role,
                u.branch_id,
                u.username,
                b.branch_name,
                b.branch_code,
                b.manager_name,
                b.email,
                b.phone,
                b.parent_id,
                b.address,
                b.pincode,
                b.state
            FROM users u
            LEFT JOIN branches b 
                ON u.branch_id = b.branch_id
            WHERE u.user_id = %s
        """, (user_id,))
        
        user_profile = cur.fetchone()
        
        if not user_profile:
            return jsonify({"error": "User profile not found"}), 404
            
        return jsonify({
            "message": "Profile retrieved successfully",
            "profile": user_profile
        }), 200
        
    except mysql.connector.Error as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()
        conn.close()


# ---------------- UPDATE PROFILE ----------------
# ---------------- UPDATE PROFILE ----------------
@bp.route('/update_profile', methods=['PUT']) 
@token_required
def update_profile(current_user):   # ✅ Accept current_user here
    user_id = current_user['user_id']
    branch_id = current_user['branch_id']

    print(f"[DEBUG] Current User: {current_user}")  # ✅ Debugging

    data = request.get_json()
    print(f"[DEBUG] Incoming Data: {data}")  # ✅ Debugging
    
    manager_name = data.get('manager_name')
    email = data.get('email')
    phone = data.get('phone')
    address = data.get('address')
    pincode = data.get('pincode')
    state = data.get('state')
    
  

    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)

    try:
        # Check if email already exists for another branch
        cur.execute("SELECT branch_id FROM branches WHERE email = %s AND branch_id != %s", (email, branch_id))
        if cur.fetchone():
            print(f"[ERROR] Email '{email}' already exists for another branch")
            return jsonify({"error": "Email already exists for another branch"}), 400

        # Check if phone already exists for another branch
        if phone:
            cur.execute("SELECT branch_id FROM branches WHERE phone = %s AND branch_id != %s", (phone, branch_id))
            if cur.fetchone():
                print(f"[ERROR] Phone '{phone}' already exists for another branch")
                return jsonify({"error": "Phone number already exists for another branch"}), 400

        # ✅ Update query
        cur.execute("""
            UPDATE branches 
            SET manager_name = %s, email = %s, 
                phone = %s, address = %s, pincode = %s, state = %s
            WHERE branch_id = %s
        """, (manager_name, email, phone, address, pincode, state, branch_id))

        print(f"[DEBUG] Rows affected: {cur.rowcount}")

        if cur.rowcount == 0:
            print("[INFO] No changes were made")
            return jsonify({"message": "No changes were made"}), 200

        conn.commit()
        print("[SUCCESS] Profile updated in DB")

        # Fetch updated profile
        cur.execute("""
            SELECT 
                u.user_id,
                u.role,
                u.branch_id,
                u.username,
                b.branch_name,
                b.branch_code,
                b.manager_name,
                b.email,
                b.phone,
                b.parent_id,
                b.address,
                b.pincode,
                b.state
            FROM users u
            LEFT JOIN branches b 
                ON u.branch_id = b.branch_id
            WHERE u.user_id = %s
        """, (user_id,))
        updated_profile = cur.fetchone()

        print(f"[DEBUG] Updated Profile: {updated_profile}")

        return jsonify({
            "message": "Profile updated successfully",
            "profile": updated_profile
        }), 200

    except mysql.connector.Error as e:
        conn.rollback()
        print(f"[DB ERROR] {e}")
        return jsonify({"error": f"Database error: {str(e)}"}), 500
    except Exception as ex:
        print(f"[UNEXPECTED ERROR] {ex}")
        return jsonify({"error": f"Unexpected error: {str(ex)}"}), 500
    finally:
        cur.close()
        conn.close()
        print("[INFO] DB connection closed")

@bp.route('/change-password', methods=['POST'])
@token_required
def change_password(current_user):
    data = request.get_json()
    
    # Validate required fields
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    current_password = data.get('current_password')
    new_password = data.get('new_password')
    confirm_password = data.get('confirm_password')
    
    if not all([current_password, new_password, confirm_password]):
        return jsonify({"error": "All fields are required"}), 400
    
    # Check if new passwords match
    if new_password != confirm_password:
        return jsonify({"error": "New passwords do not match"}), 400
    
    # Check password complexity
    if len(new_password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long"}), 400
    
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    
    try:
        # Get user's current password hash
        cur.execute("""
            SELECT password_hash 
            FROM users 
            WHERE user_id = %s
        """, (current_user['user_id'],))
        user = cur.fetchone()
        
        if not user:
            return jsonify({"error": "User not found"}), 404
        
        # Verify current password
        if not check_password_hash(user['password_hash'], current_password):
            return jsonify({"error": "Current password is incorrect"}), 400
        
        # Hash the new password
        new_password_hash = generate_password_hash(new_password)
        
        # Update password in database
        cur.execute("""
            UPDATE users 
            SET password_hash = %s 
            WHERE user_id = %s
        """, (new_password_hash, current_user['user_id']))
        
        conn.commit()
        
        return jsonify({
            "message": "Password changed successfully"
        }), 200
        
    except Exception as e:
        conn.rollback()
        print(f"Password change error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500
        
    finally:
        cur.close()
        conn.close()