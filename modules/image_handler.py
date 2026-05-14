# -*- coding: utf-8 -*-
"""
兼职答疑AI评估系统 - 图片处理模块
功能：下载图片、OCR识别、注入题目内容
"""

import os
import json
import hashlib
import base64
import requests
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class ImageOCRResult:
    """OCR识别结果"""
    url: str
    local_path: str
    text: str
    success: bool
    error: Optional[str] = None


class ImageHandler:
    """图片处理器"""

    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.output_dir = self.config.get('output_dir', 'output/images')
        self.ocr_api = self.config.get('ocr_api', 'builtin')  # builtin / tencent / baidu

        # 创建输出目录
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

    def download_image(self, url: str, session: requests.Session = None) -> Optional[bytes]:
        """下载图片"""
        if not url or not url.startswith(('http://', 'https://')):
            return None

        try:
            s = session or requests
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            resp = s.get(url, headers=headers, timeout=30)
            if resp.status_code == 200:
                return resp.content
        except Exception as e:
            print(f"[!] 下载失败 {url}: {e}")
        return None

    def save_image(self, content: bytes, filename: str) -> str:
        """保存图片到本地"""
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'wb') as f:
            f.write(content)
        return filepath

    def ocr_by_builtin(self, image_path: str) -> str:
        """
        使用内置能力（WorkBuddy AI）进行OCR
        提示：可以调用mini-agent或mmx-cli进行OCR
        """
        # 方案1：调用AI读取图片内容
        # 这里预留接口，实际使用时对接AI
        return f"[图片内容请AI识别: {image_path}]"

    def ocr_by_tencent(self, image_path: str, secret_id: str, secret_key: str) -> str:
        """
        腾讯云OCR
        文档: https://cloud.tencent.com/document/product/866/17598
        """
        # 使用腾讯云OCR API
        # 需要安装: pip install tencentcloud-sdk-python
        # 这里预留接口
        return ""

    def ocr_recognize(self, image_path: str) -> str:
        """OCR识别图片中的文字"""
        if self.ocr_api == 'builtin':
            return self.ocr_by_builtin(image_path)
        elif self.ocr_api == 'tencent':
            secret_id = self.config.get('tencent_secret_id')
            secret_key = self.config.get('tencent_secret_key')
            if secret_id and secret_key:
                return self.ocr_by_tencent(image_path, secret_id, secret_key)
        return "[OCR未配置]"

    def process_qa_images(self, qa_pairs: List[Dict],
                          download: bool = True) -> List[Dict]:
        """
        处理问答对中的图片

        参数：
            qa_pairs: 问答对列表（来自preprocess.py的输出）
            download: 是否下载图片到本地
        返回：
            增强后的问答对列表（新增image_text字段）
        """
        session = requests.Session()
        results = []

        for qa in qa_pairs:
            enhanced = qa.copy()

            # 处理提问图片
            if qa.get('question_images'):
                question_texts = []
                for img_url in qa['question_images']:
                    if download:
                        content = self.download_image(img_url, session)
                        if content:
                            # 生成文件名
                            img_hash = hashlib.md5(img_url.encode()).hexdigest()[:8]
                            ext = self._get_ext(img_url)
                            local_path = self.save_image(content, f"{img_hash}{ext}")
                            # OCR识别
                            ocr_text = self.ocr_recognize(local_path)
                            question_texts.append(ocr_text)
                    else:
                        # 直接OCR
                        question_texts.append(self.ocr_by_builtin(img_url))

                enhanced['question_image_text'] = '\n'.join(question_texts)
            else:
                enhanced['question_image_text'] = ''

            # 处理回复图片
            if qa.get('answer_images'):
                answer_texts = []
                for img_url in qa['answer_images']:
                    if download:
                        content = self.download_image(img_url, session)
                        if content:
                            img_hash = hashlib.md5(img_url.encode()).hexdigest()[:8]
                            ext = self._get_ext(img_url)
                            local_path = self.save_image(content, f"{img_hash}{ext}")
                            ocr_text = self.ocr_recognize(local_path)
                            answer_texts.append(ocr_text)
                    else:
                        answer_texts.append(self.ocr_by_builtin(img_url))

                enhanced['answer_image_text'] = '\n'.join(answer_texts)
            else:
                enhanced['answer_image_text'] = ''

            # 合并所有内容用于评估
            enhanced['full_question'] = self._combine_content(
                qa.get('question_content', ''),
                enhanced.get('question_image_text', '')
            )
            enhanced['full_answer'] = self._combine_content(
                qa.get('answer_content', ''),
                enhanced.get('answer_image_text', '')
            )

            results.append(enhanced)

        print(f"[OK] 已处理 {len(results)} 个问答对的图片")
        return results

    def _get_ext(self, url: str) -> str:
        """从URL提取扩展名"""
        if '?' in url:
            url = url.split('?')[0]
        ext = os.path.splitext(url)[-1].lower()
        return ext if ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp'] else '.jpg'

    def _combine_content(self, text: str, image_text: str) -> str:
        """合并文字和图片OCR内容"""
        parts = []
        if text:
            parts.append(text)
        if image_text and image_text != '[OCR未配置]':
            parts.append(f"[图片内容]\n{image_text}")
        return '\n\n'.join(parts)

    def save(self, data: List[Dict], output_path: str = 'qa_pairs_with_images.json'):
        """保存增强后的数据"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"[OK] 增强数据已保存至: {output_path}")
        return output_path


# 使用示例
if __name__ == '__main__':
    handler = ImageHandler({
        'output_dir': 'output/images',
        'ocr_api': 'builtin'
    })

    with open('output/qa_pairs.json', 'r', encoding='utf-8') as f:
        qa_pairs = json.load(f)

    enhanced = handler.process_qa_images(qa_pairs)
    handler.save(enhanced)
