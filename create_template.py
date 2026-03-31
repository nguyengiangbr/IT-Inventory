import openpyxl # type: ignore
import os

def create_template():
    DB_FILE = 'data.xlsx'
    
    # Define sheets and headers exactly as in app.py
    sheet_configs = {
        "Optical": ["ID", "ĐIỂM", "PORT", "TÊN THIẾT BỊ", "VỊ TRÍ TỦ", "ĐIỂM ĐẾN", "TÊN ODF", "TÌNH TRẠNG", "GHI CHÚ", "Converter"],
        "AP": ["TÊN THIẾT BỊ", "IP", "LOẠI THIẾT BỊ", "TÌNH TRẠNG"],
        "Camera": ["TÊN THIẾT BỊ", "IP", "VỊ TRÍ", "HÃNG", "SERIAL", "TÌNH TRẠNG"],
        "Handheld": ["TÊN THIẾT BỊ", "IP", "Mã TOPX", "SERIAL", "LOẠI THIẾT BỊ", "TÌNH TRẠNG"],
        "PTP": ["TÊN THIẾT BỊ", "IP", "VỊ TRÍ", "HÃNG", "SERIAL", "TÌNH TRẠNG"],
        "Wifi": ["TÊN THIẾT BỊ", "IP", "LOẠI THIẾT BỊ", "TÌNH TRẠNG"],
        "Route": ["End_Device", "Hops"],
        "PC & Printer": ["ID", "ID TÀI SẢN", "LOẠI THIẾT BỊ", "MODEL", "IP", "MAC", "SERIAL", "PHÒNG_BAN", "NGƯỜI SỬ DỤNG", "TÌNH TRẠNG", "GHI CHÚ"]
    }

    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    for sheet_name, headers in sheet_configs.items():
        ws = wb.create_sheet(title=sheet_name)
        ws.append(headers)
        
        # Add a sample row for Optical
        if sheet_name == "Optical":
            ws.append(["1", "1", "1/1", "Switch-Core", "CAB-01", "PC-Admin-01", "ODF-01", "Đang sử dụng", "Sample", "No"])

    # Formatting headers
    from openpyxl.styles import Font, PatternFill # type: ignore
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")

    for sheet in wb.sheetnames:
        ws = wb[sheet]
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
        
        # Auto-adjust column width
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                val_str = str(cell.value or "")
                char_count = len(val_str)
                if char_count > max_length:
                    max_length = char_count
            
            # Use explicit int cast and float addition to satisfy linter
            max_len_val = int(max_length)
            adjusted_width = float(max_len_val) + 2.0
            ws.column_dimensions[column].width = adjusted_width

    wb.save(DB_FILE)
    print(f"Created template {DB_FILE} with {len(sheet_configs)} sheets.")

if __name__ == "__main__":
    create_template()
