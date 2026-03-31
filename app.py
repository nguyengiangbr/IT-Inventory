import os
import json
import datetime
import re
import logging
import itertools # type: ignore
from typing import cast
from flask import Flask, render_template, request, redirect, flash, session, send_file, url_for, jsonify # type: ignore
from werkzeug.security import generate_password_hash, check_password_hash # type: ignore
import nmap # type: ignore
import openpyxl # type: ignore
import networkx as nx # type: ignore
import matplotlib # type: ignore
matplotlib.use('Agg')
import matplotlib.pyplot as plt # type: ignore

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = 'it_inventory_manager_secret_key'

def get_db_path():
    site = session.get('current_site', 'TCTT').upper()
    return f'data_{site}.xlsx'

# Check users.json
if not os.path.exists('users.json'):
    with open('users.json', 'w') as f:
        json.dump({"admin": {"password": generate_password_hash("admin"), "role": "admin"}}, f)

def log_audit(user, action, details):
    log_file = "audit_log.json"
    entry = {"timestamp": datetime.datetime.now().isoformat(), "user": user, "action": action, "details": details}
    logs = []
    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            try:
                logs = json.load(f)
            except (json.JSONDecodeError, ValueError):
                logger.error("Could not parse audit_log.json, starting fresh.")
                logs = []
    logs.append(entry)
    with open(log_file, "w") as f:
        json.dump(logs, f, indent=4)

def init_db(path):
    if not os.path.exists(path):
        wb = openpyxl.Workbook()
        sheets = ["Optical", "AP", "Camera", "Handheld", "PTP", "Wifi", "Route", "PC & Printer"]
        for i, s_name in enumerate(sheets):
            ws = wb.active if i == 0 else wb.create_sheet(s_name)
            if i == 0:
                ws.title = s_name
            
            # Setup base headers
            if s_name == "Optical":
                ws.append(["ID", "ĐIỂM", "PORT", "TÊN THIẾT BỊ", "VỊ TRÍ TỦ", "ĐIỂM ĐẾN", "TÊN ODF", "TÌNH TRẠNG", "GHI CHÚ", "Converter"])
            elif s_name in ["AP", "Wifi"]:
                ws.append(["TÊN THIẾT BỊ", "IP", "LOẠI THIẾT BỊ", "TÌNH TRẠNG"])
            elif s_name == "Camera":
                ws.append(["TÊN THIẾT BỊ", "IP", "VỊ TRÍ", "HÃNG", "SERIAL", "TÌNH TRẠNG"])
            elif s_name == "Handheld":
                ws.append(["TÊN THIẾT BỊ", "IP", "Mã TOPX", "SERIAL", "LOẠI THIẾT BỊ", "TÌNH TRẠNG"])
            elif s_name == "PTP":
                ws.append(["TÊN THIẾT BỊ", "IP", "VỊ TRÍ", "HÃNG", "SERIAL", "TÌNH TRẠNG"])
            elif s_name == "Route":
                ws.append(["End_Device", "Hops"])
            elif s_name == "PC & Printer":
                ws.append(["ID", "ID TÀI SẢN", "LOẠI THIẾT BỊ", "MODEL", "IP", "MAC", "SERIAL", "PHÒNG_BAN", "NGƯỜI SỬ DỤNG", "TÌNH TRẠNG", "GHI CHÚ"])
        wb.save(path)

global_wb = None
global_wb_mtime = 0
global_wb_site = None

def get_db() -> openpyxl.Workbook:
    global global_wb, global_wb_mtime, global_wb_site
    path = get_db_path()
    site = session.get('current_site', 'TCTT').upper()
    
    if not os.path.exists(path):
        init_db(path)
        
    current_mtime = os.path.getmtime(path)
    # Reload if modified externally OR site changed
    if global_wb is None or site != global_wb_site or current_mtime > global_wb_mtime + 2:
        try:
            global_wb = openpyxl.load_workbook(path)
            global_wb_mtime = os.path.getmtime(path)
            global_wb_site = site
        except Exception as e:
            logger.error(f"Error loading workbook {path}: {e}")
            init_db(path)
            global_wb = openpyxl.load_workbook(path)
            global_wb_mtime = os.path.getmtime(path)
            global_wb_site = site
    return global_wb

def sync_db() -> None:
    global global_wb, global_wb_mtime
    if global_wb:
        path = get_db_path()
        try:
            global_wb.save(path)
            global_wb_mtime = os.path.getmtime(path)
        except Exception as e:
            logger.error(f"Error saving workbook {path}: {e}")

def get_records(sheet_name: str) -> tuple[list[dict], list[str]]:
    try:
        wb = get_db()
        if sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            data = list(ws.values)
            headers = []
            records = []
            if len(data) > 0:
                headers = [str(h) for h in data[0] if h is not None]
                # Use islice to skip header row without slicing for linter
                for idx, row in enumerate(itertools.islice(data, 1, None), start=2):
                    if any(v is not None and str(v).strip() != "" for v in row):
                        rec = {headers[i]: (row[i] if len(row) > i and row[i] is not None else "") for i in range(len(headers))}
                        rec['_row_idx'] = idx
                        records.append(rec)
            return records, headers
    except Exception as e:
        logger.error(f"Error reading local Excel DB for {sheet_name}: {e}")
    return [], []

@app.before_request
def require_login():
    allowed_routes = ['login', 'static', 'manifest', 'service_worker']
    endpoint = (request.endpoint or '')
    is_allowed = False
    for r in allowed_routes:
        if r == endpoint:
            is_allowed = True
            break
    if not is_allowed and 'user' not in session:
        return redirect(url_for('login'))
    if 'current_site' not in session:
        session['current_site'] = 'TCTT'

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        try:
            with open('users.json', 'r') as f:
                users = json.load(f)
            if username in users and check_password_hash(users[username]['password'], password):
                session['user'] = username
                session['role'] = users[username].get('role', 'user')
                log_audit(username, "Login", "User logged in")
                return redirect(url_for('dashboard'))
        except Exception as e:
            logger.error(f"Login error: {e}")
        flash('Invalid username or password', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    log_audit(session.get('user', 'Unknown'), "Logout", "User logged out")
    session.pop('user', None)
    session.pop('role', None)
    return redirect(url_for('login'))

@app.route('/')
def dashboard():
    return render_template('dashboard.html')

@app.route('/manifest.json')
def manifest():
    return send_file('static/manifest.json')

@app.route('/sw.js')
def service_worker():
    return send_file('static/sw.js', mimetype='application/javascript')

@app.route('/module/<name>', methods=['GET'])
def module_view(name):
    records, headers = get_records(name)
    cabinet_list = []
    if name == 'Optical':
        cabs = set()
        for r in records:
            if isinstance(r, dict):
                c = str(r.get('VỊ TRÍ TỦ', '')).strip()
                if c: cabs.add(c)
        cabinet_list = sorted(list(cabs))
    return render_template('module.html', module_name=name, records=records, headers=headers, cabinet_list=cabinet_list)

@app.route('/module/<name>/save', methods=['POST'])
def save_record(name):
    if session.get('role') != 'admin':
        flash('Permission denied. Admin only.', 'danger')
        return redirect(url_for('module_view', name=name))
    
    row_idx = request.form.get('_row_idx')
    redirect_url = request.form.get('redirect_url')
    try:
        wb = get_db()
        ws = wb[name]
        data_iter = ws.values
        # Get first row manually instead of indexing [0]
        data = list(data_iter)
        headers = []
        if data:
            headers = [str(h) for h in data[0] if h is not None]
        
        new_row = []
        current_site = session.get('current_site', 'TCTT').upper()
        
        for h in headers:
            val = request.form.get(h, "")
            h_upper = str(h).strip().upper()
            if h_upper in ['CẢNG', 'SITE', 'CANG'] and not val.strip():
                val = current_site
            new_row.append(val)
        
        if row_idx: # Edit
            row_num = int(row_idx)
            for i, val in enumerate(new_row):
                ws.cell(row=row_num, column=i+1, value=val)
            action = "Edited"
        else: # Add
            ws.append(new_row)
            action = "Added"
            
        sync_db()
        log_audit(session['user'], action, f"{action} record in {name}")
        flash(f'Record successfully {action.lower()}!', 'success')
    except Exception as e:
        logger.error(f"Error saving record: {e}")
        flash(f'Error saving record: {e}', 'danger')
        
    if redirect_url:
        return redirect(redirect_url)
    return redirect(url_for('module_view', name=name))

@app.route('/module/<name>/delete/<int:row_idx>')
def delete_record(name, row_idx):
    if session.get('role') != 'admin':
        flash('Permission denied. Admin only.', 'danger')
        return redirect(url_for('module_view', name=name))
        
    try:
        wb = get_db()
        ws = wb[name]
        ws.delete_rows(row_idx)
        sync_db()
        log_audit(session['user'], "Deleted", f"Deleted row {row_idx} from {name}")
        flash('Record deleted successfully!', 'success')
    except Exception as e:
        logger.error(f"Error deleting record: {e}")
        flash(f'Error deleting record: {e}', 'danger')
        
    return redirect(url_for('module_view', name=name))

@app.route('/visualizer/cabinets')
def visualizer_cabinets():
    records, _ = get_records('Optical')
    cabinets = set()
    for row in records:
        if isinstance(row, dict):
            cab = str(row.get('VỊ TRÍ TỦ', '')).strip()
            if cab:
                cabinets.add(cab)
    return render_template('cabinets.html', cabinets=sorted(list(cabinets)))

@app.route('/visualizer/cabinet/<cabinet_name>')
def show_cabinet(cabinet_name):
    records, headers = get_records('Optical')
    odfs = {}
    for row in records:
        cab = str(row.get('VỊ TRÍ TỦ', '')).strip()
        if cab == cabinet_name:
            odf = str(row.get('TÊN ODF', '')).strip()
            port = str(row.get('PORT', '')).strip()
            status = str(row.get('TÌNH TRẠNG', '')).strip()
            if odf:
                if odf not in odfs:
                    odfs[odf] = []
                odfs[odf].append({'port': port, 'status': status, 'full_row': row})
    
    # Sort ports per ODF
    def extract_num(p):
        m = re.search(r'\d+', str(p['port']))
        return int(m.group()) if m else 999
        
    for odf in odfs:
        odfs[odf].sort(key=extract_num)

    return render_template('cabinet_view.html', cabinet_name=cabinet_name, odfs=odfs, headers=headers)

@app.route('/api/ping/<ip>')
def api_ping(ip):
    # Basic IP format validation to prevent command injection
    if not re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', ip) and \
       not re.match(r'^[a-zA-Z0-9\.-]+$', ip):
        return jsonify({'status': 'error', 'message': 'Invalid IP address'})
    
    # Run ping command (Windows)
    import subprocess
    try:
        # Use -n 1 for a single ping
        process = subprocess.Popen(['ping', '-n', '1', ip], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stdout, stderr = process.communicate()
        
        # Filter output for only the main reply line
        lines = stdout.splitlines()
        reply_line = ""
        for line in lines:
            line_upper = line.upper()
            if "REPLY FROM" in line_upper or "REQUEST TIMED OUT" in line_upper or "DESTINATION HOST UNREACHABLE" in line_upper:
                reply_line = line.strip()
                break
        
        if not reply_line:
            # Fallback if specific line not found (e.g. unknown error)
            reply_line = stdout.strip().splitlines()[-1] if stdout.strip() else "No response from ping command."

        if process.returncode == 0:
            return jsonify({'status': 'success', 'output': reply_line})
        else:
            return jsonify({'status': 'error', 'output': reply_line})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route('/api/trace_port')
def api_trace_port():
    cab = request.args.get('cab')
    port = request.args.get('port')
    
    records_tuple = get_records('Optical')
    records = records_tuple[0]
    
    start_row = None
    if isinstance(records, list):
        for r in records:
            if isinstance(r, dict) and \
               str(r.get('VỊ TRÍ TỦ', '')).strip() == cab and \
               str(r.get('PORT', '')).strip() == port:
                start_row = r
                break
            
    if not isinstance(start_row, dict):
        return jsonify({'status': 'error', 'message': 'Không tìm thấy dữ liệu port này'})

    device_name = str(start_row.get('TÊN THIẾT BỊ', '')).strip()
    order_val = str(start_row.get('ĐIỂM', '')).strip()
    
    if device_name and device_name.lower() != 'none' and order_val and order_val.lower() != 'none':
        route_ports = [r for r in records if isinstance(r, dict) and str(r.get('TÊN THIẾT BỊ', '')).strip() == device_name]
        
        def get_order(row):
            if not isinstance(row, dict): return 999
            val = str(row.get('ĐIỂM', '999')).strip()
            m = re.search(r'\d+', val)
            return int(m.group()) if m else 999
            
        route_ports.sort(key=get_order)
        
        path = []
        for r in route_ports:
            if isinstance(r, dict):
                p_val = r.get('PORT', 'N/A')
                c_val = r.get('VỊ TRÍ TỦ', 'N/A')
                node = f"{p_val}-{c_val}"
                if node not in path:
                    path.append(node)
            
        if any(x in device_name.lower() for x in ["server", "switch", "router", "pc", "máy"]):
            if device_name not in path:
                path.append(device_name)
            
        return jsonify({'status': 'success', 'path': path})

    # FALLBACK: Recursive Logic
    path = []
    visited = set()
    current_cab = cab
    current_port = port
    
    while current_cab and current_port:
        key = f"{current_cab}|{current_port}"
        if key in visited:
            break
        visited.add(key)
        
        current_node = f"{current_port}-{current_cab}"
        if not path or path[-1] != current_node:
            path.append(current_node)
        
        found_row = next((r for r in records if str(r.get('VỊ TRÍ TỦ', '')).strip() == current_cab and str(r.get('PORT', '')).strip() == current_port), None)
        if not found_row:
            break
        
        jumper = str(found_row.get('TÊN THIẾT BỊ', '')).strip()
        jumper_next = None
        if "-" in jumper and any(char.isdigit() for char in jumper) and len(jumper) > 3:
             for r in records:
                 rc = str(r.get('VỊ TRÍ TỦ', '')).strip()
                 rp = str(r.get('PORT', '')).strip()
                 if f"{rp}-{rc}" == jumper:
                     jumper_next = (rc, rp) # (cab, port)
                     break
        
        if jumper_next:
            current_cab, current_port = jumper_next
            continue
            
        dest = str(found_row.get('ĐIỂM ĐẾN', '')).strip()
        if not dest:
            break
        if any(x in dest.lower() for x in ["server", "switch", "router", "pc", "máy"]):
            path.append(dest)
            break
            
        cable_next = None
        for r in records:
            rc = str(r.get('VỊ TRÍ TỦ', '')).strip()
            rp = str(r.get('PORT', '')).strip()
            if f"{rp}-{rc}" == dest:
                cable_next = (rc, rp)
                break
        
        if isinstance(cable_next, tuple) and len(cable_next) == 2:
            current_cab, current_port = cable_next
        else:
            path.append(dest)
            break
            
    return jsonify({'status': 'success', 'path': path})

@app.route('/trace/<device_name>')
def trace_route(device_name: str):
    records_tuple = get_records('Route')
    routes = []
    if records_tuple and isinstance(records_tuple[0], list):
        routes = records_tuple[0]
            
    target_route = None
    for r in routes:
        if isinstance(r, dict) and str(r.get('End_Device')).strip() == device_name:
            target_route = r
            break

    if not isinstance(target_route, dict):
        flash(f"No route found for device {device_name}", "warning")
        return redirect(request.referrer or url_for('dashboard'))
        
    hops_str = str(target_route.get('Hops', ''))
    if not hops_str:
        flash(f"Route for {device_name} has no Hops defined.", "warning")
        return redirect(request.referrer)
        
    path_nodes = [hop.strip() for hop in hops_str.split('->')]
    
    G = nx.DiGraph()
    for i in range(len(path_nodes)-1):
        G.add_edge(path_nodes[i], path_nodes[i+1])
        
    plt.figure(figsize=(10, 6))
    pos = nx.spring_layout(G)
    nx.draw(G, pos, with_labels=True, node_color='lightblue', edge_color='red', node_size=3000, font_size=10, font_weight='bold', arrows=True)
    graph_filename = f"trace_{device_name.replace(' ', '_')}.png"
    graph_path = os.path.join(app.static_folder, 'images', graph_filename)
    os.makedirs(os.path.dirname(graph_path), exist_ok=True)
    plt.savefig(graph_path)
    plt.close()
    
    log_audit(session['user'], "Trace Route", f"Traced route for {device_name}")
    return render_template('trace.html', device_name=device_name, path_nodes=list(reversed(path_nodes)), graph_url=url_for('static', filename=f'images/{graph_filename}'))

@app.route('/scan', methods=['GET', 'POST'])
def scan_network():
    if request.method == 'POST':
        ip_range = request.form.get('ip_range', '192.168.1.0/24')
        try:
            nmap_path = r"C:\Program Files (x86)\Nmap"
            if nmap_path not in os.environ.get("PATH", "") and os.path.exists(nmap_path):
                os.environ["PATH"] += os.pathsep + nmap_path
                
            nm = nmap.PortScanner()
            nm.scan(hosts=ip_range, arguments='-sn')
            devices = []
            for host in nm.all_hosts():
                mac = nm[host]['addresses'].get('mac', 'Unknown')
                devices.append({'ip': host, 'mac': mac})
            
            def ip_sort_key(x):
                return [int(part) for part in str(x.get('ip', '0.0.0.0')).split('.') if part.isdigit()]
                
            devices.sort(key=ip_sort_key)
            log_audit(session['user'], "Nmap Scan", f"Scanned range {ip_range}")
            return jsonify({'status': 'success', 'devices': devices})
        except Exception as e:
            logger.error(f"Nmap scan error: {e}")
            return jsonify({'status': 'error', 'message': str(e)})
    return render_template('nmap.html')

@app.route('/export/<module_name>', methods=['GET', 'POST'])
def export_module(module_name):
    try:
        records, all_headers = get_records(module_name)
        
        # Handle selective export if indices provided via POST
        if request.method == 'POST':
            selected_indices = request.form.getlist('indices')
            if selected_indices:
                selected_ints = [int(str(idx)) for idx in selected_indices if str(idx).isdigit()]
                records = [r for r in records if r.get('_row_idx') in selected_ints]
        
        # Prepare safe filename and Excel workbook
        site = session.get('current_site', 'TCTT')
        file_name = f"{module_name}_{site}.xlsx"
        file_name = re.sub(r'[^\w\.\-]', '_', file_name)
        if not file_name.lower().endswith('.xlsx'):
            file_name += '.xlsx'
            
        wb = openpyxl.Workbook()
        ws = wb.active
        
        # Sanitize sheet title (max 31 chars, no invalid chars)
        sheet_title = re.sub(r'[*?:\[\]\\/]', '_', str(module_name))
        import itertools
        ws.title = "".join(itertools.islice(sheet_title, 31))
        
        # Ensure headers always exist even if filtered list is empty
        headers = list(all_headers)
        export_headers = [h for h in headers if not str(h).startswith('_')]
        ws.append(export_headers)
        
        if records:
            for r in records:
                if isinstance(r, dict):
                    ws.append([r.get(h, "") for h in export_headers])
                    
        # Stream directly from memory (BytesIO)
        from io import BytesIO
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        log_audit(session.get('user', 'Unknown'), "Export", f"Exported {len(records)} records from {module_name}")
        
        return send_file(
            output,
            as_attachment=True,
            download_name=file_name,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    except Exception as e:
        logger.error(f"Error exporting Excel for {module_name}: {e}")
        flash(f"Lỗi xuất file Excel: {str(e)}", "danger")
        return redirect(request.referrer or url_for('module_view', name=module_name))

@app.route('/audit_log')
def view_audit_log():
    logs = []
    try:
        if os.path.exists("audit_log.json"):
            with open("audit_log.json", "r") as f:
                logs = json.load(f)
    except Exception as e:
        logger.error(f"Error loading audit log: {e}")
    return render_template('audit_log.html', logs=list(reversed(logs)))

@app.route('/set_site/<site>')
def set_site(site):
    if site.upper() in ['TCCT', 'TCIT', 'TCTT']:
        session['current_site'] = site.upper()
        flash(f"Đã chuyển sang quản lý cảng: {site.upper()}", "info")
    return redirect(request.referrer or url_for('dashboard'))

@app.context_processor
def inject_site():
    return dict(current_site=session.get('current_site', 'TCTT'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
