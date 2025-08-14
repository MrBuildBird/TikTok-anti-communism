#!/usr/bin/env python3
"""
測試__UNIVERSAL_DATA_FOR_REHYDRATION__方法
"""
import json
from playwright.sync_api import sync_playwright
import time

def test_universal_data_method(username: str):
    """測試__UNIVERSAL_DATA_FOR_REHYDRATION__方法"""
    print(f"測試用戶: @{username}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            viewport={'width': 1280, 'height': 720},
            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
        )
        
        page = context.new_page()
        
        try:
            print(f"導航到: https://www.tiktok.com/@{username}")
            page.goto(f'https://www.tiktok.com/@{username}', wait_until='networkidle')
            time.sleep(3)
            
            # 提取__UNIVERSAL_DATA_FOR_REHYDRATION__數據
            universal_data = page.evaluate('''
                () => {
                    const script = document.querySelector('script#__UNIVERSAL_DATA_FOR_REHYDRATION__');
                    if (script && script.textContent) {
                        try {
                            return JSON.parse(script.textContent);
                        } catch (e) {
                            return { error: 'JSON解析失敗: ' + e.message };
                        }
                    }
                    return { error: '找不到__UNIVERSAL_DATA_FOR_REHYDRATION__' };
                }
            ''')
            
            if 'error' not in universal_data:
                print("✅ 成功提取__UNIVERSAL_DATA_FOR_REHYDRATION__數據！")
                
                # 分析數據結構
                if '__DEFAULT_SCOPE__' in universal_data:
                    default_scope = universal_data['__DEFAULT_SCOPE__']
                    print(f"__DEFAULT_SCOPE__鍵: {list(default_scope.keys())}")
                    
                    # 尋找用戶和影片相關數據
                    for key, value in default_scope.items():
                        if isinstance(value, dict):
                            if 'UserModule' in str(value) or 'ItemModule' in str(value):
                                print(f"\n在 {key} 中找到模組數據:")
                                print(f"  數據鍵: {list(value.keys()) if isinstance(value, dict) else '非字典'}")
                                
                                # 檢查UserModule
                                if 'UserModule' in value:
                                    user_module = value['UserModule']
                                    print(f"  UserModule鍵: {list(user_module.keys())}")
                                    
                                    if 'users' in user_module:
                                        users = user_module['users']
                                        print(f"  找到 {len(users)} 個用戶")
                                        
                                        for user_id, user_data in users.items():
                                            print(f"    用戶 {user_id}:")
                                            print(f"      用戶名: {user_data.get('uniqueId', 'N/A')}")
                                            print(f"      暱稱: {user_data.get('nickname', 'N/A')}")
                                            if 'stats' in user_data:
                                                stats = user_data['stats']
                                                print(f"      粉絲數: {stats.get('followerCount', 'N/A')}")
                                                print(f"      追蹤數: {stats.get('followingCount', 'N/A')}")
                                                print(f"      影片數: {stats.get('videoCount', 'N/A')}")
                                
                                # 檢查ItemModule
                                if 'ItemModule' in value:
                                    item_module = value['ItemModule']
                                    print(f"  ItemModule包含 {len(item_module)} 個項目")
                                    
                                    videos = []
                                    for item_id, item_data in item_module.items():
                                        if isinstance(item_data, dict) and 'desc' in item_data:
                                            videos.append({
                                                'id': item_data.get('id'),
                                                'desc': item_data.get('desc'),
                                                'createTime': item_data.get('createTime'),
                                                'stats': item_data.get('stats', {})
                                            })
                                    
                                    print(f"  找到 {len(videos)} 個影片")
                                    for i, video in enumerate(videos[:5]):  # 只顯示前5個
                                        print(f"    影片 {i+1}:")
                                        print(f"      ID: {video['id']}")
                                        print(f"      描述: {video['desc'][:50]}...")
                                        if 'playCount' in video['stats']:
                                            print(f"      觀看數: {video['stats']['playCount']:,}")
                                        if 'diggCount' in video['stats']:
                                            print(f"      點讚數: {video['stats']['diggCount']:,}")
                                        if 'commentCount' in video['stats']:
                                            print(f"      評論數: {video['stats']['commentCount']:,}")
                                        
                                        # 創建標準格式
                                        standard_video = {
                                            'aweme_id': video['id'],
                                            'desc': video['desc'],
                                            'create_time': video['createTime'],
                                            'statistics': {
                                                'play_count': video['stats'].get('playCount', 0),
                                                'digg_count': video['stats'].get('diggCount', 0),
                                                'comment_count': video['stats'].get('commentCount', 0),
                                                'share_count': video['stats'].get('shareCount', 0)
                                            }
                                        }
                                        
                                        if i == 0:  # 保存第一個影片作為示例
                                            with open(f'sample_video_{username}.json', 'w', encoding='utf-8') as f:
                                                json.dump(standard_video, f, ensure_ascii=False, indent=2)
                                            print(f"      ✅ 示例影片數據已保存到: sample_video_{username}.json")
                    
                    # 保存完整數據以供分析
                    with open(f'universal_data_{username}.json', 'w', encoding='utf-8') as f:
                        json.dump(universal_data, f, ensure_ascii=False, indent=2)
                    print(f"\n完整數據已保存到: universal_data_{username}.json")
                    
                    return universal_data
                else:
                    print("數據中沒有__DEFAULT_SCOPE__")
            else:
                print(f"❌ 提取失敗: {universal_data['error']}")
                
        except Exception as e:
            print(f"❌ 錯誤: {e}")
        finally:
            browser.close()
    
    return None

if __name__ == "__main__":
    # 測試用戶
    test_users = ["mrbeast"]  # 先測試一個確定有效的用戶
    
    for user in test_users:
        print(f"\n{'='*60}")
        print(f"測試用戶: @{user}")
        print(f"{'='*60}")
        
        result = test_universal_data_method(user)
        
        if result:
            print("✅ 測試成功!")
            break
        else:
            print("❌ 測試失敗")
        
        time.sleep(2)