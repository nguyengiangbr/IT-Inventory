
import openpyxl
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

dir_path = r"h:\My Drive\2.Working\2. Code\IT_Inventory_Manager"
files = ["data_TCCT.xlsx", "data_TCIT.xlsx", "data_TCTT.xlsx"]
target_sheets = ["AP", "Access Point", "AccessPoint", "Wifi"]

for f in files:
    path = os.path.join(dir_path, f)
    if os.path.exists(path):
        try:
            wb = openpyxl.load_workbook(path, data_only=True)
            print(f"File: {f}")
            for sheet_name in wb.sheetnames:
                if any(t.upper() in sheet_name.upper() for t in target_sheets):
                    ws = wb[sheet_name]
                    if ws.max_row > 0:
                        headers = [str(cell.value) for cell in ws[1]]
                        print(f"  Found Sheet: {sheet_name} Headers: {headers}")
            wb.close()
        except Exception as e:
            print(f"Error reading {f}: {e}")
    else:
        print(f"File: {f} NOT FOUND")
