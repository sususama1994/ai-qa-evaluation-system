# -*- coding: utf-8 -*-
"""
WPS内嵌图片提取器
专门处理 =DISPIMG() 格式的内嵌图片，提取为独立文件
"""

import os
import sys
import hashlib
import zipfile
from pathlib import Path
from datetime import datetime
import openpyxl
from openpyxl.drawing.image import Image as XLImage


class WPSImageExtractor:
    """WPS/Excel内嵌图片提取器"""

    def __init__(self, excel_path: str, output_dir: str = None):
        self.excel_path = excel_path
        self.output_dir = output_dir or os.path.splitext(excel_path)[0] + '_images'
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

        self.wb = openpyxl.load_workbook(excel_path, data_only=True)
        self.image_map = {}  # 存储提取的图片信息

    def extract_all_images(self) -> dict:
        """
        从所有Sheet中提取所有内嵌图片

        返回：
            {
                'sheet_name': {
                    'cell_address': {
                        'image_id': 'ID_xxx',
                        'local_path': '/path/to/image.jpg',
                        'original_formula': '=DISPIMG(...)'
                    }
                }
            }
        """
        results = {}

        for sheet_name in self.wb.sheetnames:
            ws = self.wb[sheet_name]
            results[sheet_name] = {}

            print(f"处理 Sheet: {sheet_name}")

            # 方法1: 通过ws._images获取openpyxl识别的图片
            for idx, img in enumerate(ws._images):
                anchor = img.anchor
                if hasattr(anchor, '_from') and hasattr(anchor._from, 'cell'):
                    cell_ref = f"{anchor._from.col_letter}{anchor._from.row}"

                    # 生成文件名
                    img_hash = hashlib.md5(f"{sheet_name}_{cell_ref}_{idx}".encode()).hexdigest()[:8]
                    ext = self._detect_image_format(img)
                    filename = f"{img_hash}{ext}"
                    local_path = os.path.join(self.output_dir, filename)

                    # 保存图片
                    if hasattr(img, '_data'):
                        with open(local_path, 'wb') as f:
                            f.write(img._data())
                        print(f"  提取图片: {cell_ref} -> {filename}")

                        results[sheet_name][cell_ref] = {
                            'image_id': f"img_{idx}",
                            'local_path': local_path,
                            'filename': filename
                        }

            # 方法2: 从WPS公式中提取图片ID
            for row in ws.iter_rows():
                for cell in row:
                    if cell.value and isinstance(cell.value, str):
                        if 'DISPIMG' in cell.value:
                            # 提取图片ID
                            import re
                            match = re.search(r'DISPIMG\("([^"]+)"', cell.value)
                            if match:
                                img_id = match.group(1)
                                cell_ref = cell.coordinate
                                results[sheet_name][cell_ref] = {
                                    'image_id': img_id,
                                    'local_path': None,  # 需要用其他方法提取
                                    'formula': cell.value
                                }
                                print(f"  发现WPS图片: {cell_ref} | ID: {img_id}")

        self.image_map = results
        return results

    def _detect_image_format(self, img) -> str:
        """根据图片类型检测扩展名"""
        if hasattr(img, 'path'):
            ext = os.path.splitext(img.path)[-1].lower()
            if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']:
                return ext
        return '.png'  # 默认

    def extract_from_xlsx_zip(self) -> dict:
        """
        从xlsx文件（本质是zip）中直接提取图片文件
        这是最可靠的方法
        """
        results = {}

        # xlsx文件本质是zip
        xlsx_path = self.excel_path

        # 获取所有图片文件
        with zipfile.ZipFile(xlsx_path, 'r') as zf:
            image_files = [f for f in zf.namelist() if 'media' in f.lower() or 'image' in f.lower()]
            print(f"\n在xlsx中发现 {len(image_files)} 个媒体文件:")
            for f in image_files:
                print(f"  - {f}")

            # 提取图片到输出目录
            img_counter = 0
            for img_path in image_files:
                img_data = zf.read(img_path)
                img_hash = hashlib.md5(img_data).hexdigest()[:8]
                ext = os.path.splitext(img_path)[-1] or '.png'
                filename = f"img_{img_hash[:8]}{ext}"
                local_path = os.path.join(self.output_dir, filename)

                with open(local_path, 'wb') as f:
                    f.write(img_data)

                results[img_path] = {
                    'filename': filename,
                    'local_path': local_path,
                    'size': len(img_data)
                }
                img_counter += 1
                print(f"  提取: {filename} ({len(img_data)} bytes)")

        return results

    def map_images_to_cells(self) -> list:
        """
        尝试将提取的图片与Excel单元格关联

        返回：
            [{'row': 1, 'col': 1, 'image_path': '...', 'cell_value': '...'}]
        """
        mappings = []

        # 读取原始数据
        ws = self.wb.active

        for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
            for col_idx, cell in enumerate(row, start=1):
                cell_value = str(cell.value) if cell.value else ''

                # 查找DISPIMG公式
                if 'DISPIMG' in cell_value:
                    import re
                    match = re.search(r'DISPIMG\("([^"]+)"', cell_value)
                    if match:
                        img_id = match.group(1)
                        mappings.append({
                            'row': row_idx,
                            'col': col_idx,
                            'cell_address': cell.coordinate,
                            'image_id': img_id,
                            'message_type': row[2].value if len(row) > 2 else '',
                            'sender': row[4].value if len(row) > 4 else '',
                            'cell_value': cell_value[:100]
                        })

        return mappings

    def generate_report(self, output_path: str = None):
        """生成图片提取报告"""
        if output_path is None:
            output_path = os.path.join(self.output_dir, 'extraction_report.txt')

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("WPS内嵌图片提取报告\n")
            f.write("=" * 60 + "\n\n")

            f.write(f"源文件: {self.excel_path}\n")
            f.write(f"输出目录: {self.output_dir}\n")
            f.write(f"提取时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            f.write("-" * 60 + "\n")
            f.write("单元格图片映射:\n")
            f.write("-" * 60 + "\n")

            mappings = self.map_images_to_cells()
            for m in mappings:
                f.write(f"\n{m['cell_address']} | {m['sender']} | {m['message_type']}\n")
                f.write(f"  ID: {m['image_id']}\n")
                f.write(f"  值: {m['cell_value']}\n")

            f.write(f"\n\n共发现 {len(mappings)} 个内嵌图片\n")

        print(f"\n报告已保存: {output_path}")
        return output_path


def main():
    # 处理用户提供的文件
    excel_path = 'C:/Users/Administrator/Downloads/客户群聊天记录2026-04-15.xlsx'

    print("=" * 60)
    print("WPS内嵌图片提取器")
    print("=" * 60)

    extractor = WPSImageExtractor(excel_path)

    # 方法1: 直接从xlsx(zip)中提取所有图片
    print("\n[Step 1] 从xlsx中提取所有媒体文件...")
    image_files = extractor.extract_from_xlsx_zip()

    # 方法2: 映射图片到单元格
    print("\n[Step 2] 映射图片到单元格...")
    mappings = extractor.map_images_to_cells()
    print(f"发现 {len(mappings)} 个DISPIMG公式")

    # 生成报告
    print("\n[Step 3] 生成提取报告...")
    report_path = extractor.generate_report()

    print("\n" + "=" * 60)
    print("提取完成!")
    print("=" * 60)
    print(f"图片保存目录: {extractor.output_dir}")
    print(f"共提取 {len(image_files)} 个图片文件")
    print(f"报告文件: {report_path}")


if __name__ == '__main__':
    main()
