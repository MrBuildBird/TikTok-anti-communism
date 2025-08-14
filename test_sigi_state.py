#!/usr/bin/env python3
"""
測試SIGI_STATE方法抓取TikTok數據
基於savemytiktoks.org的方法
"""
import json
from playwright.sync_api import sync_playwright
import time

def test_sigi_state_method(username: str):
    """使用SIGI_STATE方法測試TikTok數據抓取"""
    print(f"測試用戶: {username}")
    
    with sync_playwright() as p:
        # 使用Chrome瀏覽器，更好的兼容性
        browser = p.chromium.launch(headless=False, args=[
            '--disable-blink-features=AutomationControlled',
            '--exclude-switches=enable-automation',
            '--disable-extensions'
        ])
        
        context = browser.new_context(
            viewport={'width': 1280, 'height': 720},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        
        page = context.new_page()
        
        try:
            # 導航到用戶頁面
            print(f"導航到: https://www.tiktok.com/@{username}")
            page.goto(f'https://www.tiktok.com/@{username}', wait_until='networkidle')
            
            # 等待頁面完全載入
            print("等待頁面載入...")
            time.sleep(3)
            
            # 檢查是否存在SIGI_STATE
            sigi_exists = page.evaluate('''
                () => {
                    const script = document.querySelector('script#SIGI_STATE');
                    return script ? true : false;
                }
            ''')
            
            print(f"SIGI_STATE 存在: {sigi_exists}")
            
            if sigi_exists:
                # 提取SIGI_STATE數據
                sigi_data = page.evaluate('''
                    () => {
                        const script = document.querySelector('script#SIGI_STATE');
                        if (script && script.textContent) {
                            try {
                                return JSON.parse(script.textContent);
                            } catch (e) {
                                return { error: 'JSON解析失敗: ' + e.message };
                            }
                        }
                        return { error: '找不到SIGI_STATE內容' };
                    }
                ''')
                
                if 'error' not in sigi_data:
                    print("成功提取SIGI_STATE數據！")
                    print(f"數據鍵: {list(sigi_data.keys())}")
                    
                    # 尋找用戶和影片數據
                    if 'UserModule' in sigi_data:
                        user_module = sigi_data['UserModule']
                        print(f"UserModule 鍵: {list(user_module.keys())}")
                        
                        if 'users' in user_module:
                            users = user_module['users']
                            print(f"找到 {len(users)} 個用戶")
                            
                            for user_id, user_data in users.items():
                                print(f"\n用戶 {user_id}:")
                                print(f"  用戶名: {user_data.get('uniqueId', 'N/A')}")
                                print(f"  暱稱: {user_data.get('nickname', 'N/A')}")
                                print(f"  粉絲數: {user_data.get('stats', {}).get('followerCount', 'N/A')}")
                    
                    # 尋找影片數據
                    if 'ItemModule' in sigi_data:
                        item_module = sigi_data['ItemModule']
                        print(f"\nItemModule 包含 {len(item_module)} 個項目")
                        
                        videos = []
                        for item_id, item_data in item_module.items():
                            if 'desc' in item_data:  # 這可能是影片
                                videos.append({
                                    'id': item_data.get('id'),
                                    'desc': item_data.get('desc'),
                                    'createTime': item_data.get('createTime'),
                                    'stats': item_data.get('stats', {})
                                })
                        
                        print(f"找到 {len(videos)} 個影片")
                        for i, video in enumerate(videos[:5]):  # 只顯示前5個
                            print(f"  影片 {i+1}: {video['desc'][:50]}...")
                            print(f"    觀看數: {video['stats'].get('playCount', 'N/A')}")
                            print(f"    點讚數: {video['stats'].get('diggCount', 'N/A')}")
                    
                    # 保存數據以供分析
                    with open(f'sigi_data_{username}.json', 'w', encoding='utf-8') as f:
                        json.dump(sigi_data, f, ensure_ascii=False, indent=2)
                    print(f"\n數據已保存到: sigi_data_{username}.json")
                    
                    return sigi_data
                else:
                    print(f"提取失敗: {sigi_data['error']}")
            else:
                print("頁面中找不到SIGI_STATE元素")
                
                # 檢查頁面是否被重定向或阻擋
                current_url = page.url
                print(f"當前URL: {current_url}")
                
                page_title = page.title()
                print(f"頁面標題: {page_title}")
                
        except Exception as e:
            print(f"錯誤: {e}")
        finally:
            browser.close()
    
    return None

if __name__ == "__main__":
    # 測試著名的TikTok用戶
    test_users = ["khaby.lame"]  # 移除@符號
    
    for user in test_users:
        print(f"\n{'='*50}")
        print(f"測試用戶: @{user}")
        print(f"{'='*50}")
        
        result = test_sigi_state_method(user)
        
        if result:
            print("✅ 測試成功")
        else:
            print("❌ 測試失敗")
        
        print("\n等待5秒後繼續...")
        time.sleep(5)