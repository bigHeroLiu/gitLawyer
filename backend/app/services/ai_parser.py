import os
import json
import httpx
from typing import Optional, List, Dict, Any, Union
import re
from datetime import datetime

OLLAMA_BASE_URL = "http://10.163.252.75:11434"
OLLAMA_MODEL = "qwen3.6:35b"

DOCUMENT_TYPE_MAPPING = {
    ".pdf": "pdf",
    ".doc": "word",
    ".docx": "word",
    ".txt": "text",
    ".xls": "excel",
    ".xlsx": "excel",
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
}

FIELD_MAPPINGS = {
    'case_number': [
        '案件编号', '案号', '案件号', '法院案号',
        '一审案号', '二审案号', '执行案号', '仲裁案号', '案号/编号'
    ],
    'case_name': [
        '案件名称', '案名', '案件', '案件简称', '案件标题',
        '纠纷名称', '案件事由'
    ],
    'cause_of_action': [
        '案由', '案由名称', '事由',
    ],
    'specific_content': [
        '具体内容', '内容', '事项内容', '具体事项', '工作内容', '事项',
        '具体工作', '重点工作内容', '重点工作'
    ],
    'case_type': [
        '案件类型', '类型', '案件类别', '类别', '案件性质'
    ],
    'risk_level': [
        '风险等级', '风险级别', '风险', '等级', '重大案件'
    ],
    'stage': [
        '阶段', '案件阶段', '当前阶段', '诉讼阶段', '审理阶段', '状态'
    ],
    'subject_amount': [
        '标的额', '标的', '争议金额', '争议标的', '涉案金额', '涉案标的',
        '标的金额', '争议金额(元)', '标的额(元)', '金额'
    ],
    'claim_amount': [
        '诉请金额', '诉讼请求金额', '索赔金额', '请求金额', '诉请标的',
        '原告诉请', '诉讼请求', '请求数额'
    ],
    'recovery_amount': [
        '回款金额', '已回款', '回收金额', '已回收金额', '回款', '已收回金额',
        '挽回损失', '挽损金额', '实际回款'
    ],
    'plaintiff': [
        '原告', '申请人', '起诉人', '申诉人', '权利人', '债权人', '我方'
    ],
    'defendant': [
        '被告', '被申请人', '被起诉人', '被申诉人', '义务人', '债务人',
        '对方', '对方当事人', '相对方'
    ],
    'third_party': [
        '第三人', '利害关系人', '其他当事人'
    ],
    'court_name': [
        '法院', '审理法院', '受理法院', '管辖法院', '承办法院', '仲裁委',
        '仲裁机构', '审理机关'
    ],
    'case_number_court': [
        '法院案号', '案号', '审理案号', '正式案号', '法院编号'
    ],
    'judge_name': [
        '法官', '承办法官', '审判长', '主审法官', '仲裁员', '审判员'
    ],
    'lawyer_name': [
        '律师', '代理律师', '承办律师', '主办律师', '代理人', '委托代理人',
        '负责律师', '经办律师'
    ],
    'lawyer_firm': [
        '律所', '律师事务所', '代理机构', '委托律所', '律所名称', '代理律所'
    ],
    'lawyer_fee': [
        '律师费', '代理费', '法律服务费', '律师代理费', '委托费用'
    ],
    'summary': [
        '案件摘要', '摘要', '案件简述', '案情简介', '案件简介', '案情摘要',
        '事实与理由', '案情', '案件事实'
    ],
    'current_status': [
        '当前状态', '进展', '案件进展', '最新进展', '审理进度', '进度',
        '当前情况', '最新状态', '案件状态'
    ],
    'next_action': [
        '下一步', '下一步行动', '后续工作', '下一步工作', '后续计划',
        '待办事项', '后续跟进'
    ],
    'filing_date': [
        '立案日期', '立案时间', '起诉日期', '受理日期', '立案时间',
        '一审立案日期', '仲裁申请日期'
    ],
    'first_instance_date': [
        '一审日期', '一审开庭日期', '一审审理日期', '一审时间'
    ],
    'second_instance_date': [
        '二审日期', '二审开庭日期', '二审审理日期', '二审时间', '上诉日期'
    ],
    'retrial_date': [
        '再审日期', '再审开庭日期', '再审审理日期', '再审时间'
    ],
    'execution_date': [
        '执行日期', '执行立案日期', '申请执行日期', '执行时间'
    ],
    'closed_date': [
        '结案日期', '结案时间', '判决日期', '裁定日期', '调解日期',
        '归档日期', '审结日期'
    ],
    'result': [
        '判决结果', '审理结果', '案件结果', '处理结果', '结案结果',
        '裁判结果', '调解结果'
    ],
    'judgment_amount': [
        '判决金额', '裁判金额', '调解金额', '认定金额', '支持金额'
    ],
    'department': [
        '部门', '所属部门', '责任部门', '经办部门', '承办部门'
    ],
    'handler': [
        '经办人', '负责人', '承办人', '责任人', '跟进人', '案件负责人'
    ],
    'remark': [
        '备注', '说明', '备注说明', '其他说明', '补充说明', '备注信息'
    ]
}

LEDGER_TYPE_KEYWORDS = {
    '非诉': ['非诉', '非诉讼', '催收', '发函', '调解', '具体内容', '具体工作', '重点工作', '下一步工作计划', '待协助', '业务对接人', '启动时间', '预计完成时间'],
    '诉讼-劳动': ['劳动', '劳动争议', '劳动合同', '工伤', '劳动仲裁', '仲裁', '商事仲裁'],
    '诉讼-经销商': ['经销商', 'HT', '合同纠纷', '买卖合同'],
    '诉讼-非经销商': ['QQ', '欠款', '货款', '买卖'],
    '执行': ['执行', '强制执行', '执行案件'],
    '已结案': ['已结', '结案', '已完结', '归档']
}

NON_LITIGATION_HEADERS = [
    '序号', '重点工作', '具体工作', '最新进展', '启动时间', '预计完成时间',
    '下一步工作计划', '待协助', '待解决问题', '责任人', '业务对接人'
]


def get_document_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    return DOCUMENT_TYPE_MAPPING.get(ext, "other")


def clean_header(header: str) -> str:
    header = str(header).strip()
    header = re.sub(r'\s+', '', header)
    return header


def clean_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)
    return str(value).strip()


def extract_text_from_pdf(file_path: str) -> str:
    try:
        import PyPDF2
        text_parts = []
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(f"[第{i+1}页]\n{page_text}")
        return "\n\n".join(text_parts) if text_parts else "[PDF内容为空]"
    except Exception as e:
        return f"[PDF解析失败: {str(e)}]"


def extract_text_from_docx(file_path: str) -> str:
    try:
        from docx import Document
        doc = Document(file_path)
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        text = "\n".join(paragraphs)

        tables_text = []
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                if row_text:
                    tables_text.append(row_text)
        if tables_text:
            text += "\n\n[表格内容]\n" + "\n".join(tables_text)

        return text if text.strip() else "[DOCX内容为空]"
    except Exception as e:
        return f"[DOCX解析失败: {str(e)}]"


def extract_text_from_txt(file_path: str) -> str:
    encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'latin1']
    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except Exception:
            continue
    return "[TXT解析失败: 无法识别编码]"


def extract_rows_from_excel(file_path: str) -> List[Dict[str, Any]]:
    file_path_lower = file_path.lower()
    is_xlsx = file_path_lower.endswith('.xlsx')

    # For .xlsx, use openpyxl directly
    if is_xlsx:
        return _extract_with_openpyxl(file_path)

    # For .xls, try xlrd first, then openpyxl, then HTML fallback
    try:
        return _extract_with_xlrd(file_path)
    except Exception as e1:
        try:
            return _extract_with_openpyxl(file_path)
        except Exception as e2:
            try:
                return _extract_from_html_table(file_path)
            except Exception as e3:
                print(f"Excel解析失败 (xlrd: {e1}, openpyxl: {e2}, html: {e3})")
                import traceback
                traceback.print_exc()
                return []


def _process_sheet_rows_xlrd(sheet, num_cols: int) -> List[Dict[str, Any]]:
    """Process rows from xlrd sheet into list of dicts."""
    rows = []
    if sheet.nrows < 2:
        return rows

    # Skip leading empty/title rows to find the actual header row
    # Look for rows that contain recognizable column names
    header_row_idx = None
    for idx in range(min(5, sheet.nrows)):
        row_vals = [sheet.cell_value(idx, i) for i in range(num_cols)]
        row_text = " ".join(str(v) for v in row_vals if v).lower()
        if any(kw in row_text for kw in ['序号', '案件名称', '案件编号', '编号', '标的', '原告', '被告', '重点工作', '具体工作', '阶段', '法院', '案号']):
            header_row_idx = idx
            break

    if header_row_idx is None:
        # Fallback: find first non-empty row
        for idx in range(min(5, sheet.nrows)):
            row_vals = [sheet.cell_value(idx, i) for i in range(num_cols)]
            if any(str(v).strip() for v in row_vals):
                header_row_idx = idx
                break

    if header_row_idx is None:
        header_row_idx = 0

    headers = [str(sheet.cell_value(header_row_idx, i)).strip() if sheet.cell_value(header_row_idx, i) else f"列{i}" for i in range(num_cols)]
    headers = [clean_header(h) for h in headers]

    first_data_row = None
    for row_idx in range(header_row_idx + 1, sheet.nrows):
        row_values = [sheet.cell_value(row_idx, i) for i in range(num_cols)]
        if any(cell for cell in row_values if cell):
            first_data_row = row_values
            break

    has_seq_header = any('序号' in h for h in headers)
    has_number_first_col = False
    if first_data_row:
        fc = first_data_row[0] if first_data_row else None
        has_number_first_col = fc is not None and isinstance(fc, (int, float))

    if has_seq_header and has_number_first_col:
        current_case = {}
        for row_idx in range(header_row_idx + 1, sheet.nrows):
            row_values = [sheet.cell_value(row_idx, i) for i in range(num_cols)]
            if not any(cell for cell in row_values if cell):
                continue
            first_cell = row_values[0] if row_values else None
            is_new_case = first_cell is not None and isinstance(first_cell, (int, float)) and first_cell > 0
            if is_new_case:
                if current_case and any(current_case.values()):
                    rows.append(current_case)
                current_case = {}
                for i, cell in enumerate(row_values):
                    header = headers[i] if i < len(headers) else f"列{i}"
                    current_case[header] = clean_value(cell)
            else:
                for i, cell in enumerate(row_values):
                    header = headers[i] if i < len(headers) else f"列{i}"
                    if cell and str(cell).strip():
                        if header in current_case and current_case[header]:
                            current_case[header] += " " + str(cell)
                        else:
                            current_case[header] = clean_value(cell)
        if current_case and any(current_case.values()):
            rows.append(current_case)
    else:
        current_case = {}
        last_category = ""
        for row_idx in range(header_row_idx + 1, sheet.nrows):
            row_values = [sheet.cell_value(row_idx, i) for i in range(num_cols)]
            if not any(cell for cell in row_values if cell):
                continue
            first_cell = row_values[0] if row_values else None
            second_cell = row_values[1] if len(row_values) > 1 else None
            has_category = first_cell is not None and str(first_cell).strip() not in ['', 'None']
            has_sub = second_cell is not None and str(second_cell).strip() not in ['', 'None']
            if has_category:
                last_category = str(first_cell).strip()
            if has_sub or (has_category and not current_case):
                if current_case and any(current_case.values()):
                    rows.append(current_case)
                current_case = {}
                if last_category:
                    current_case[headers[0] if headers else "类别"] = last_category
                for i, cell in enumerate(row_values):
                    header = headers[i] if i < len(headers) else f"列{i}"
                    current_case[header] = clean_value(cell)
            else:
                for i, cell in enumerate(row_values):
                    header = headers[i] if i < len(headers) else f"列{i}"
                    if cell and str(cell).strip():
                        if header in current_case and current_case[header]:
                            current_case[header] += " " + str(cell)
                        else:
                            current_case[header] = clean_value(cell)
        if current_case and any(current_case.values()):
            rows.append(current_case)

    return rows


def _extract_with_xlrd(file_path: str) -> List[Dict[str, Any]]:
    """Extract rows from .xls file using xlrd."""
    rows = []
    import xlrd
    wb = xlrd.open_workbook(file_path)
    for sheet_idx in range(wb.nsheets):
        sheet = wb.sheet_by_index(sheet_idx)
        num_cols = sheet.ncols
        rows.extend(_process_sheet_rows_xlrd(sheet, num_cols))
    return rows


def _process_sheet_openpyxl(sheet) -> List[Dict[str, Any]]:
    """Process rows from openpyxl sheet into list of dicts."""
    rows = []
    all_rows = list(sheet.iter_rows(values_only=True))
    if len(all_rows) < 2:
        return rows

    # Find the header row by looking for recognizable column names
    header_row_idx = None
    for idx in range(min(5, len(all_rows))):
        row = all_rows[idx]
        row_str = [str(cell).strip() if cell is not None else "" for cell in row]
        combined = " ".join(row_str).lower()
        if any(kw in combined for kw in ['案件', '编号', '标的', '原告', '被告', '序号', '阶段', '法院']):
            header_row_idx = idx
            break

    if header_row_idx is None:
        header_row_idx = 0
        for idx in range(min(5, len(all_rows))):
            row = all_rows[idx]
            if any(cell for cell in row if cell):
                header_row_idx = idx
                break

    headers = [clean_header(str(cell)) if cell is not None else f"列{i}" for i, cell in enumerate(all_rows[header_row_idx])]
    data_start_idx = header_row_idx + 1

    first_data_row = None
    for row_idx in range(data_start_idx, len(all_rows)):
        row = all_rows[row_idx]
        if any(cell for cell in row if cell):
            first_data_row = row
            break

    has_seq_header = any('序号' in h for h in headers) if headers else False
    has_number_first_col = False
    if first_data_row:
        fc = first_data_row[0] if first_data_row else None
        has_number_first_col = fc is not None and isinstance(fc, (int, float))

    if has_seq_header and has_number_first_col:
        current_case = {}
        for row_idx in range(data_start_idx, len(all_rows)):
            row = all_rows[row_idx]
            if not any(cell for cell in row if cell):
                continue
            first_cell = row[0] if row else None
            is_new_case = first_cell is not None and isinstance(first_cell, (int, float)) and first_cell > 0
            if is_new_case:
                if current_case and any(v for v in current_case.values() if v):
                    rows.append(current_case)
                current_case = {}
                for i, cell in enumerate(row):
                    header = headers[i] if i < len(headers) else f"列{i}"
                    current_case[header] = clean_value(cell)
            else:
                for i, cell in enumerate(row):
                    header = headers[i] if i < len(headers) else f"列{i}"
                    if cell and str(cell).strip():
                        if header in current_case and current_case[header]:
                            current_case[header] += " " + str(cell)
                        else:
                            current_case[header] = clean_value(cell)
        if current_case and any(v for v in current_case.values() if v):
            rows.append(current_case)
    else:
        current_case = {}
        last_category = ""
        for row_idx in range(data_start_idx, len(all_rows)):
            row = all_rows[row_idx]
            if not any(cell for cell in row if cell):
                continue
            first_cell = row[0] if row else None
            second_cell = row[1] if len(row) > 1 else None
            has_category = first_cell is not None and str(first_cell).strip() not in ['', 'None']
            has_sub = second_cell is not None and str(second_cell).strip() not in ['', 'None']
            if has_category:
                last_category = str(first_cell).strip()
            if has_sub or (has_category and not current_case):
                if current_case and any(v for v in current_case.values() if v):
                    rows.append(current_case)
                current_case = {}
                if last_category:
                    current_case[headers[0] if headers else "类别"] = last_category
                for i, cell in enumerate(row):
                    header = headers[i] if i < len(headers) else f"列{i}"
                    current_case[header] = clean_value(cell)
            else:
                for i, cell in enumerate(row):
                    header = headers[i] if i < len(headers) else f"列{i}"
                    if cell and str(cell).strip():
                        if header in current_case and current_case[header]:
                            current_case[header] += " " + str(cell)
                        else:
                            current_case[header] = clean_value(cell)
        if current_case and any(v for v in current_case.values() if v):
            rows.append(current_case)

    return rows


def _extract_from_html_table(file_path: str) -> List[Dict[str, Any]]:
    """Extract rows from HTML-based .xls file (common for exports from Google Sheets, WPS, etc.)."""
    from html.parser import HTMLParser
    import re
    
    class TableParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.in_table = False
            self.in_tr = False
            self.in_th = False
            self.in_td = False
            self.current_data = []
            self.current_cell = ""
            self.rows = []
        
        def handle_starttag(self, tag, attrs):
            tag = tag.lower()
            if tag == 'table':
                self.in_table = True
            elif tag == 'tr' and self.in_table:
                self.in_tr = True
                self.current_data = []
            elif tag in ('th', 'td') and self.in_tr:
                if tag == 'th':
                    self.in_th = True
                else:
                    self.in_td = True
                self.current_cell = ""
        
        def handle_endtag(self, tag):
            tag = tag.lower()
            if tag in ('th', 'td') and self.in_tr:
                self.current_data.append(self.current_cell.strip())
                self.in_th = False
                self.in_td = False
            elif tag == 'tr' and self.in_tr:
                self.rows.append(self.current_data)
                self.in_tr = False
        
        def handle_data(self, data):
            if self.in_th or self.in_td:
                self.current_cell += data
    
    rows = []
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    
    if '<table' not in content.lower():
        raise ValueError("Not an HTML table file")
    
    parser = TableParser()
    parser.feed(content)
    
    if not parser.rows:
        return []
    
    headers = [clean_header(h) for h in parser.rows[0]]
    
    for row_data in parser.rows[1:]:
        if not any(cell for cell in row_data if cell):
            continue
        row_dict = {}
        for i, cell in enumerate(row_data):
            header = headers[i] if i < len(headers) else f"列{i}"
            row_dict[header] = clean_value(cell)
        rows.append(row_dict)
    
    return rows


def _extract_with_openpyxl(file_path: str) -> List[Dict[str, Any]]:
    """Extract rows from Excel file using openpyxl."""
    rows = []
    import openpyxl
    wb = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        rows.extend(_process_sheet_openpyxl(sheet))
    wb.close()
    return rows


def parse_amount(value: Any) -> float:
    if not value:
        return 0
    if isinstance(value, (int, float)):
        return float(value)
    value = str(value).strip()
    value = value.replace('¥', '').replace('元', '').replace(',', '').replace('，', '')

    numbers = re.findall(r'[\d.]+', value)
    if numbers:
        try:
            return float(numbers[-1])
        except:
            return 0
    return 0


def parse_all_amounts(value: Any) -> List[float]:
    if not value:
        return []
    if isinstance(value, (int, float)):
        return [float(value)]
    value = str(value).strip()
    value = value.replace('¥', '').replace('元', '').replace(',', '').replace('，', '')
    parts = value.split()
    result = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        try:
            result.append(float(part))
        except:
            numbers = re.findall(r'[\d.]+', part)
            for num in numbers:
                try:
                    result.append(float(num))
                except:
                    continue
    return result


def parse_date(value: Any) -> Optional[str]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d')
    if isinstance(value, (int, float)):
        try:
            return datetime.fromordinal(datetime(1900, 1, 1).toordinal() + int(value) - 2).strftime('%Y-%m-%d')
        except:
            return None
    value_str = str(value).strip()
    date_patterns = [
        (r'(\d{4})-(\d{1,2})-(\d{1,2})', '%Y-%m-%d'),
        (r'(\d{4})/(\d{1,2})/(\d{1,2})', '%Y/%m/%d'),
        (r'(\d{4})(\d{2})(\d{2})', '%Y%m%d'),
    ]
    for pattern, fmt in date_patterns:
        match = re.search(pattern, value_str)
        if match:
            try:
                return datetime.strptime(match.group(), fmt).strftime('%Y-%m-%d')
            except:
                continue
    return None


def match_field_name(header: str) -> Optional[str]:
    header_clean = header.strip().replace(' ', '').replace(' ', '')
    
    # Collect all matches with their keyword length for priority scoring
    best_match = None
    best_score = 0
    
    for field_name, keywords in FIELD_MAPPINGS.items():
        for keyword in keywords:
            keyword_clean = keyword.replace(' ', '').replace(' ', '')
            if not keyword_clean:
                continue
            
            score = 0
            # Exact match gets highest score
            if header_clean == keyword_clean:
                score = 1000 + len(keyword_clean)
            elif keyword_clean in header_clean or header_clean in keyword_clean:
                # Longer keywords get higher priority
                score = len(keyword_clean)
            elif header_clean.startswith(keyword_clean) or header_clean.endswith(keyword_clean):
                score = len(keyword_clean) - 1
            
            if score > best_score:
                best_score = score
                best_match = field_name
    
    return best_match


def detect_ledger_type(headers: List[str], first_row_data: Dict[str, Any]) -> str:
    all_text = ' '.join(headers) + ' ' + ' '.join(str(v) for v in first_row_data.values() if v)
    
    non_litigation_match_count = 0
    for header in headers:
        for nl_header in NON_LITIGATION_HEADERS:
            if nl_header in header:
                non_litigation_match_count += 1
                break
    
    litigation_keywords = ['原告', '被告', '法院', '案号', '判决', '起诉', '诉讼请求']
    litigation_match_count = 0
    for header in headers:
        for lit_kw in litigation_keywords:
            if lit_kw in header:
                litigation_match_count += 1
                break
    
    if non_litigation_match_count >= 3 and litigation_match_count == 0:
        return '非诉'
    
    if '非诉' in all_text or '非诉讼' in all_text:
        return '非诉'
    
    for ledger_type, keywords in LEDGER_TYPE_KEYWORDS.items():
        if ledger_type == '非诉':
            continue
        for keyword in keywords:
            if keyword in all_text:
                return ledger_type
    
    return '诉讼-非经销商'


def determine_risk_level(amount: float, existing_level: Optional[str] = None) -> str:
    if existing_level:
        return existing_level
    if amount >= 5000000:
        return '重大'
    elif amount >= 100000:
        return '普通'
    elif amount > 0:
        return '小额'
    return '普通'


def determine_case_stage(status_text: str, case_number: str) -> str:
    status_lower = str(status_text).lower() if status_text else ''
    case_num_upper = str(case_number).upper() if case_number else ''
    
    if '已结' in status_lower or '结案' in status_lower or '归档' in status_lower:
        return '已结案'
    if '执行' in status_lower or 'ZX' in case_num_upper:
        return '执行'
    if '再审' in status_lower or '再审' in case_num_upper:
        return '再审'
    if '二审' in status_lower or '上诉' in status_lower:
        return '二审'
    if '一审' in status_lower:
        return '一审'
    if '仲裁' in status_lower or 'ZC' in case_num_upper:
        return '立案'
    if '立案' in status_lower:
        return '立案'
    
    return '一审'


def determine_case_type(case_number: str, case_name: str, existing_type: Optional[str] = None) -> str:
    if existing_type and existing_type not in ['诉讼-非经销商', '']:
        return existing_type
    
    case_num_upper = str(case_number).upper() if case_number else ''
    case_name_str = str(case_name) if case_name else ''
    
    if 'HT' in case_num_upper or '经销商' in case_name_str:
        return '诉讼-经销商'
    if 'LD' in case_num_upper or '劳动' in case_name_str:
        return '诉讼-劳动'
    if 'QQ' in case_num_upper:
        return '诉讼-非经销商'
    if 'ZC' in case_num_upper or '仲裁' in case_name_str:
        return '诉讼-劳动'
    if 'ZX' in case_num_upper or '执行' in case_name_str:
        return '执行'
    if '非诉' in case_name_str:
        return '诉讼-非诉'
    
    return '诉讼-非经销商'


def extract_case_info_from_row(row_data: Dict[str, Any]) -> Dict[str, Any]:
    result = {}
    raw_values = {}
    is_non_litigation = False
    non_litigation_fields = {}
    
    for key, value in row_data.items():
        key_clean = key.strip()
        value_str = str(value).strip() if value else ""
        
        if not value_str or value_str in ['None', 'nan', '', 'NaN']:
            continue
        
        raw_values[key_clean] = value_str
        
        if any(nl_key in key_clean for nl_key in ['具体工作', '重点工作', '下一步工作计划', '待协助', '业务对接人', '启动时间', '预计完成时间']):
            is_non_litigation = True
            non_litigation_fields[key_clean] = value_str
        
        if '具体内容' in key_clean or '事项内容' in key_clean or '工作内容' in key_clean or '具体工作' in key_clean:
            is_non_litigation = True
            if 'specific_content' not in result:
                result['specific_content'] = value_str[:200]
        
        field_name = match_field_name(key_clean)
        
        if field_name:
            if field_name in ['subject_amount', 'claim_amount', 'recovery_amount', 'lawyer_fee', 'judgment_amount']:
                amount = parse_amount(value_str)
                if amount > 0:
                    if field_name == 'subject_amount' and amount >= 100:
                        result[field_name] = amount
                        if 'claim_amount' not in result:
                            result['claim_amount'] = amount
                    elif field_name != 'subject_amount':
                        result[field_name] = amount
            elif field_name in ['filing_date', 'first_instance_date', 'second_instance_date', 
                               'retrial_date', 'execution_date', 'closed_date']:
                date = parse_date(value_str)
                if date:
                    result[field_name] = date
            elif field_name == 'risk_level':
                if '重大' in value_str:
                    result['risk_level'] = '重大'
                elif '普通' in value_str:
                    result['risk_level'] = '普通'
                elif '小额' in value_str:
                    result['risk_level'] = '小额'
            elif field_name == 'case_type':
                if '劳动' in value_str:
                    result['case_type'] = '诉讼-劳动'
                elif '经销商' in value_str:
                    result['case_type'] = '诉讼-经销商'
                elif '仲裁' in value_str:
                    result['case_type'] = '诉讼-劳动'
                elif '执行' in value_str:
                    result['case_type'] = '执行'
                elif '非诉' in value_str:
                    result['case_type'] = '非诉'
                    is_non_litigation = True
            elif field_name == 'stage':
                stage_mapping = {
                    '立案': '立案', '一审': '一审', '二审': '二审',
                    '再审': '再审', '执行': '执行', '已结案': '已结案',
                    '结案': '已结案', '审理': '一审'
                }
                for k, v in stage_mapping.items():
                    if k in value_str:
                        result['stage'] = v
                        break
            elif field_name in ['summary', 'current_status', 'next_action']:
                max_len = 500 if field_name == 'summary' else 1000
                result[field_name] = value_str[:max_len]
            elif field_name in ['case_name']:
                result[field_name] = value_str[:100]
            elif field_name == 'specific_content':
                result['specific_content'] = value_str[:200]
            else:
                result[field_name] = value_str
    
    if is_non_litigation:
        if non_litigation_fields.get('具体工作'):
            result['case_name'] = non_litigation_fields['具体工作'][:100]
            result['specific_content'] = non_litigation_fields['具体工作'][:200]
        elif result.get('specific_content'):
            result['case_name'] = result['specific_content'][:100]
        
        result['case_type'] = '非诉'
        
        if 'stage' not in result:
            result['stage'] = '处理中'
        
        if not result.get('current_status') and non_litigation_fields.get('最新进展'):
            result['current_status'] = non_litigation_fields['最新进展'][:1000]
        
        if not result.get('next_action') and non_litigation_fields.get('下一步工作计划'):
            result['next_action'] = non_litigation_fields['下一步工作计划'][:1000]
        
        if not result.get('summary'):
            summary_parts = []
            if non_litigation_fields.get('具体工作'):
                summary_parts.append(f"具体工作: {non_litigation_fields['具体工作']}")
            if non_litigation_fields.get('最新进展'):
                summary_parts.append(f"最新进展: {non_litigation_fields['最新进展']}")
            if summary_parts:
                result['summary'] = ' | '.join(summary_parts)[:500]
    
    if result.get('subject_amount'):
        amount = result['subject_amount']
        if 'risk_level' not in result:
            result['risk_level'] = determine_risk_level(amount)
    
    if 'case_number' not in result and 'case_number_court' in result:
        result['case_number'] = result['case_number_court']
    
    case_number = result.get('case_number', '')
    case_name = result.get('case_name', '')
    current_status = result.get('current_status', '')
    
    if 'case_type' not in result:
        result['case_type'] = determine_case_type(case_number, case_name)
    
    if 'stage' not in result:
        result['stage'] = determine_case_stage(current_status, case_number)
    
    if 'risk_level' not in result:
        amount = result.get('subject_amount', result.get('claim_amount', 0))
        result['risk_level'] = determine_risk_level(amount)
    
    if 'case_name' not in result:
        if result.get('summary'):
            result['case_name'] = result['summary'][:50]
        elif case_number:
            result['case_name'] = f"案件-{case_number}"
        else:
            result['case_name'] = '未命名案件'
    
    if 'case_number' not in result:
        import time
        result['case_number'] = f"CASE-{int(time.time())}-{hash(str(raw_values)) % 10000:04d}"
    
    result['_raw_fields'] = list(raw_values.keys())
    result['_is_non_litigation'] = is_non_litigation
    
    return result


def is_valid_case(parsed: Dict[str, Any]) -> tuple:
    """
    验证案件数据是否有效。
    返回 (is_valid, reason) 元组。
    """
    case_name = parsed.get('case_name', '').strip()
    case_number = parsed.get('case_number', '').strip()

    if not case_name or case_name == '未命名案件':
        return False, '案件名称为空'

    if len(case_name) < 2:
        return False, '案件名称过短'

    if case_number and re.match(r'^\d+\s*$', case_number):
        return False, '案号为纯数字（可能是序号）'

    if case_number and '合计' in case_number:
        return False, '案号包含"合计"（可能是汇总行）'

    return True, ''


def parse_excel_rows_to_cases(file_path: str, file_extension: str) -> List[Dict[str, Any]]:
    rows = extract_rows_from_excel(file_path)

    if not rows:
        return []

    results = []
    skipped_count = 0
    for i, row_data in enumerate(rows):
        try:
            parsed = extract_case_info_from_row(row_data)
            if parsed.get('case_name') or parsed.get('case_number'):
                is_valid, reason = is_valid_case(parsed)
                if is_valid:
                    results.append(parsed)
                else:
                    skipped_count += 1
                    parsed['_parse_warning'] = f'已过滤: {reason}'
                    parsed['_skipped'] = True
            else:
                skipped_count += 1
        except Exception as e:
            skipped_count += 1

    if skipped_count > 0:
        print(f"Excel解析: 共 {len(rows)} 行，有效案件 {len(results)} 条，过滤 {skipped_count} 条")

    return results


def extract_text_from_image(file_path: str) -> str:
    try:
        from PIL import Image
        import pytesseract
        image = Image.open(file_path)
        text = pytesseract.image_to_string(image, lang='chi_sim+eng')
        return text if text.strip() else "[图片内容为空]"
    except Exception as e:
        return f"[图片OCR解析失败: {str(e)}]"


def extract_text_from_file(file_path: str, file_extension: str) -> str:
    if file_extension.lower() in [".xls", ".xlsx"]:
        rows = extract_rows_from_excel(file_path)
        if not rows:
            return "[Excel内容为空]"
        text_parts = []
        for i, row in enumerate(rows):
            row_text = " | ".join([f"{k}: {v}" for k, v in row.items() if v])
            text_parts.append(f"第{i+1}行: {row_text}")
        return "\n".join(text_parts)

    extractors = {
        ".pdf": extract_text_from_pdf,
        ".doc": extract_text_from_docx,
        ".docx": extract_text_from_docx,
        ".txt": extract_text_from_txt,
        ".jpg": extract_text_from_image,
        ".jpeg": extract_text_from_image,
        ".png": extract_text_from_image,
    }

    extractor = extractors.get(file_extension.lower())
    if extractor:
        try:
            result = extractor(file_path)
            return result
        except Exception as e:
            return f"[文件内容提取失败: {str(e)}]"
    else:
        return "[不支持的文件类型]"


def parse_document_with_ai(file_content: str, file_name: str) -> dict:
    system_prompt = """你是一个专业的法律文档分析助手。请分析用户上传的法律文档，提取关键信息。

请从文档中提取以下字段（如有）：
- document_type: 文档类型（合同/判决书/起诉状/答辩状/证据/其他）
- case_number: 案号
- case_name: 案件名称
- court: 法院名称
- judge: 法官姓名
- plaintiff: 原告/申请人
- defendant: 被告/被申请人
- lawyer: 代理律师
- subject_amount: 诉讼标的金额
- claim_amount: 诉请金额
- summary: 案件事实摘要（200字以内）
- key_points: 关键争议点（列表）
- deadlines: 重要期限日期
- stage: 当前阶段
- risk_level: 风险等级（重大/普通/小额）

请以JSON格式返回分析结果。如果某字段无法确定，请使用null。"""

    user_prompt = f"文档名：{file_name}\n\n文档内容：\n{file_content[:8000]}"

    try:
        with httpx.Client(timeout=httpx.Timeout(180.0, connect=30.0)) as client:
            response = client.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1500
                }
            )

            if response.status_code == 200:
                result = response.json()
                content = result.get("message", {}).get("content", "")

                if not content:
                    return {"success": False, "error": "AI未返回内容"}

                try:
                    if "```json" in content:
                        json_str = content.split("```json")[1].split("```")[0]
                    elif "```" in content:
                        json_str = content.split("```")[1].split("```")[0]
                    else:
                        json_str = content

                    parsed = json.loads(json_str.strip())

                    if isinstance(parsed.get('subject_amount'), str):
                        parsed['subject_amount'] = parse_amount(parsed['subject_amount'])
                    if isinstance(parsed.get('claim_amount'), str):
                        parsed['claim_amount'] = parse_amount(parsed['claim_amount'])

                    return {"success": True, "result": parsed}
                except json.JSONDecodeError:
                    return {"success": True, "result": {"summary": content[:1000], "_raw_response": content}}
            else:
                return {"success": False, "error": f"AI服务响应错误: {response.status_code}"}
    except httpx.TimeoutException:
        return {"success": False, "error": "AI服务响应超时"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def parse_document_simple(file_content: str, file_name: str) -> dict:
    return parse_document_with_ai(file_content, file_name)