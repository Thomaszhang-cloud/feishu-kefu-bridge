import os
import yaml
import threading
import time
import requests
from flask import Flask, request, jsonify
from playwright.sync_api import sync_playwright
from datetime import datetime

app = Flask(__name__)

def load_config():
    with open('config.yaml', 'r') as f:
        return yaml.safe_load(f)

config = load_config()

send_queue = []
last_message = ""
browser_page = None
feishu_webhook = config['feishu']['webhook']

def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def send_to_feishu(msg):
    try:
        payload = {"msg_type": "text", "content": {"text": f"客服回复：{msg}"}}
        requests.post(feishu_webhook, json=payload)
        print(f"[{get_timestamp()}] 发送飞书: {msg[:50]}...")
    except Exception as e:
        print(f"[{get_timestamp()}] 发送失败: {e}")

def run_browser():
    global last_message, browser_page
    
    print(f"[{get_timestamp()}] 启动浏览器...")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, args=['--no-sandbox'])
        context = browser.new_context()
        page = context.new_page()
        browser_page = page
        
        login_url = config['customer_service']['login_url']
        username = config['customer_service'].get('username', '')
        password = config['customer_service'].get('password', '')
        
        print(f"[{get_timestamp()}] 访问: {login_url}")
        page.goto(login_url)
        page.wait_for_load_state("networkidle", timeout=20000)
        
        if username and password:
            try:
                u_sel = config['customer_service'].get('username_selector', "input[type='text'], input[name='username']")
                p_sel = config['customer_service'].get('password_selector', "input[type='password']")
                s_sel = config['customer_service'].get('submit_selector', "button[type='submit']")
                
                page.fill(u_sel, username)
                time.sleep(0.5)
                page.fill(p_sel, password)
                time.sleep(0.5)
                page.click(s_sel)
                page.wait_for_load_state("networkidle", timeout=20000)
                print(f"[{get_timestamp()}] 登录成功")
            except Exception as e:
                print(f"[{get_timestamp()}] 登录失败: {e}")
                input("请手动登录后按 Enter 继续...")
        
        print(f"[{get_timestamp()}] 开始监听消息...")
        
        while True:
            try:
                if send_queue:
                    msg = send_queue.pop(0)
                    try:
                        c_sel = config['customer_service'].get('chat_input_selector', 'textarea.text-input')
                        b_sel = config['customer_service'].get('send_btn_selector', '.btn-send')
                        page.fill(c_sel, msg)
                        page.click(b_sel)
                        print(f"[{get_timestamp()}] 发送: {msg[:30]}...")
                    except Exception as e:
                        print(f"[{get_timestamp()}] 发送失败: {e}")
                
                try: