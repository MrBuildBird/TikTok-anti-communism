#!/usr/bin/env python3
"""
測試替代的TikTok數據抓取方法
"""
import json
from playwright.sync_api import sync_playwright
import time
import re

def test_alternative_methods(username: str):
    """測試多種TikTok數據抓取方法"""
    print(f"測試用戶: @{username}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={'width': 1280, 'height': 720},
            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
        )
        
        page = context.new_page()
        
        try:
            # 方法1: 檢查網頁中的所有script標籤
            print("方法1: 檢查所有script標籤...")
            page.goto(f'https://www.tiktok.com/@{username}', wait_until='networkidle')
            time.sleep(3)
            
            scripts_content = page.evaluate('''
                () => {
                    const scripts = Array.from(document.querySelectorAll('script'));
                    const results = [];
                    
                    scripts.forEach((script, index) => {
                        if (script.textContent) {
                            const content = script.textContent;
                            // 尋找包含用戶數據的script
                            if (content.includes('uniqueId') || 
                                content.includes('itemList') || 
                                content.includes('aweme') ||
                                content.includes('user') && content.includes('stats')) {
                                results.push({
                                    index: index,
                                    id: script.id || 'no-id',
                                    length: content.length,
                                    preview: content.substring(0, 200)
                                });
                            }
                        }
                    });
                    
                    return results;
                }
            ''')
            
            print(f"找到 {len(scripts_content)} 個可能包含數據的script標籤")
            for script in scripts_content:
                print(f"  Script {script['index']} (ID: {script['id']}, 長度: {script['length']})")
                print(f"    預覽: {script['preview'][:100]}...")
            
            # 方法2: 監聽網路請求
            print("\n方法2: 監聽網路請求...")
            intercepted_data = []
            
            def handle_request(request):
                if 'tiktok.com' in request.url and any(keyword in request.url for keyword in ['/api/', '/aweme/', '/user/', '/item/']):
                    print(f"  攔截請求: {request.url[:100]}...")
            
            def handle_response(response):
                if 'tiktok.com' in response.url and any(keyword in response.url for keyword in ['/api/', '/aweme/', '/user/', '/item/']):
                    print(f"  攔截響應: {response.url[:100]}... (狀態: {response.status})")
                    try:
                        if response.status == 200:
                            content_type = response.headers.get('content-type', '')
                            if 'application/json' in content_type:
                                text = response.text()
                                if text and len(text) > 10:
                                    intercepted_data.append({
                                        'url': response.url,
                                        'data': text[:500] + '...' if len(text) > 500 else text
                                    })
                                    print(f"    成功獲取JSON數據，長度: {len(text)}")
                    except Exception as e:
                        print(f"    處理響應錯誤: {e}")
            
            page.on('request', handle_request)
            page.on('response', handle_response)
            
            # 重新載入頁面以捕獲請求
            page.reload(wait_until='networkidle')
            time.sleep(5)
            
            # 方法3: 檢查window對象中的數據
            print("\n方法3: 檢查window對象...")
            window_data = page.evaluate('''
                () => {
                    const keys = Object.keys(window);
                    const tiktokKeys = keys.filter(key => 
                        key.toLowerCase().includes('tiktok') || 
                        key.toLowerCase().includes('app') ||
                        key.toLowerCase().includes('data') ||
                        key.toLowerCase().includes('user')
                    );
                    
                    const result = {};
                    tiktokKeys.forEach(key => {
                        try {
                            const value = window[key];
                            if (value && typeof value === 'object') {
                                result[key] = Object.keys(value).slice(0, 10); // 只取前10個鍵
                            } else {
                                result[key] = typeof value;
                            }
                        } catch (e) {
                            result[key] = 'error: ' + e.message;
                        }
                    });
                    
                    return result;
                }
            ''')
            
            print(f"Window對象中的潛在數據: {list(window_data.keys())}")
            for key, value in window_data.items():
                print(f"  {key}: {value}")
            
            # 保存攔截到的數據
            if intercepted_data:
                print(f"\n攔截到 {len(intercepted_data)} 個API響應")
                with open(f'intercepted_data_{username}.json', 'w', encoding='utf-8') as f:
                    json.dump(intercepted_data, f, ensure_ascii=False, indent=2)
                print(f"攔截數據已保存到: intercepted_data_{username}.json")
                return True
            else:
                print("未能攔截到有效的API數據")
                return False
                
        except Exception as e:
            print(f"錯誤: {e}")
            return False
        finally:
            browser.close()

if __name__ == "__main__":
    # 測試不同的用戶
    test_users = ["mrbeast", "charlidamelio", "addison"]  # 嘗試其他用戶
    
    for user in test_users:
        print(f"\n{'='*60}")
        print(f"測試用戶: @{user}")
        print(f"{'='*60}")
        
        success = test_alternative_methods(user)
        
        if success:
            print("✅ 找到數據!")
            break
        else:
            print("❌ 未找到數據")
        
        print("\n等待3秒後繼續...")
        time.sleep(3)