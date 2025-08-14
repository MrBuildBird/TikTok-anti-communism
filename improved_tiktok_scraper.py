#!/usr/bin/env python3
"""
改進的TikTok爬蟲
結合了__UNIVERSAL_DATA_FOR_REHYDRATION__和API攔截方法
"""
import json
import time
import asyncio
from playwright.async_api import async_playwright
from datetime import datetime

class ImprovedTikTokScraper:
    def __init__(self, headless=False, wait_time=5000):
        self.headless = headless
        self.wait_time = wait_time
        self.user_data = None
        self.videos_data = []
        self.api_responses = []
    
    async def scrape_user_videos(self, username: str, max_videos: int = 5):
        """
        抓取用戶的最新影片
        
        Args:
            username: TikTok用戶名（不需要@符號）
            max_videos: 最多抓取的影片數量
            
        Returns:
            dict: 包含用戶信息和影片列表的字典
        """
        print(f"🚀 開始抓取用戶: @{username}")
        
        async with async_playwright() as p:
            # 啟動瀏覽器
            browser = await p.chromium.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--exclude-switches=enable-automation',
                    '--disable-extensions',
                    '--no-sandbox'
                ]
            )
            
            # 創建移動設備上下文
            context = await browser.new_context(
                viewport={'width': 375, 'height': 812},  # iPhone X尺寸
                user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
                device_scale_factor=3,
                is_mobile=True,
                has_touch=True
            )
            
            page = await context.new_page()
            
            # 設置API響應攔截
            await self._setup_response_interceptor(page)
            
            try:
                # 方法1: 導航到用戶頁面並提取初始數據
                print(f"📱 導航到用戶頁面...")
                await page.goto(f'https://www.tiktok.com/@{username}', wait_until='networkidle')
                
                # 等待頁面完全載入
                await asyncio.sleep(3)
                
                # 提取Universal Data
                universal_data = await self._extract_universal_data(page)
                if universal_data:
                    self.user_data = self._parse_user_data(universal_data)
                    print(f"✅ 獲取用戶數據: {self.user_data['nickname']} ({self.user_data['followerCount']:,} 粉絲)")
                
                # 方法2: 滾動頁面觸發更多API請求
                print(f"📜 滾動頁面以觸發影片加載...")
                await self._scroll_and_wait(page)
                
                # 等待API響應
                await asyncio.sleep(2)
                
                # 方法3: 解析API響應中的影片數據
                self.videos_data = await self._parse_api_responses(max_videos)
                
                # 如果還沒有足夠的影片，嘗試點擊加載更多
                if len(self.videos_data) < max_videos:
                    await self._try_load_more(page, max_videos)
                
                print(f"🎬 成功獲取 {len(self.videos_data)} 個影片")
                
                # 構建結果
                result = {
                    'user': self.user_data,
                    'videos': self.videos_data[:max_videos],
                    'scraped_at': datetime.now().isoformat(),
                    'total_videos_found': len(self.videos_data)
                }
                
                return result
                
            except Exception as e:
                print(f"❌ 抓取錯誤: {e}")
                return None
            finally:
                await browser.close()
    
    async def _setup_response_interceptor(self, page):
        """設置API響應攔截器"""
        async def handle_response(response):
            url = response.url
            
            # 只關注TikTok的API響應
            if 'tiktok.com' in url and '/api/' in url:
                if any(pattern in url for pattern in ['/post/item_list', '/user/detail', '/aweme/v1/feed']):
                    try:
                        if response.status == 200:
                            content_type = response.headers.get('content-type', '')
                            if 'application/json' in content_type:
                                text = await response.text()
                                if text and len(text) > 10:
                                    self.api_responses.append({
                                        'url': url,
                                        'data': json.loads(text),
                                        'timestamp': time.time()
                                    })
                                    print(f"📡 攔截API響應: {url.split('/')[-1].split('?')[0]} ({len(text)} bytes)")
                    except Exception as e:
                        print(f"⚠️  API響應處理錯誤: {e}")
        
        page.on('response', handle_response)
    
    async def _extract_universal_data(self, page):
        """提取Universal Data"""
        return await page.evaluate('''
            () => {
                const script = document.querySelector('script#__UNIVERSAL_DATA_FOR_REHYDRATION__');
                if (script && script.textContent) {
                    try {
                        return JSON.parse(script.textContent);
                    } catch (e) {
                        return null;
                    }
                }
                return null;
            }
        ''')
    
    def _parse_user_data(self, universal_data):
        """解析用戶數據"""
        try:
            user_detail = universal_data['__DEFAULT_SCOPE__']['webapp.user-detail']
            user_info = user_detail['userInfo']
            user = user_info['user']
            stats = user.get('stats', {})
            
            return {
                'id': user.get('id'),
                'uniqueId': user.get('uniqueId'),
                'nickname': user.get('nickname'),
                'avatarLarger': user.get('avatarLarger'),
                'signature': user.get('signature', ''),
                'followerCount': stats.get('followerCount', 0),
                'followingCount': stats.get('followingCount', 0),
                'videoCount': stats.get('videoCount', 0),
                'heartCount': stats.get('heartCount', 0)
            }
        except Exception as e:
            print(f"⚠️  用戶數據解析錯誤: {e}")
            return {}
    
    async def _scroll_and_wait(self, page):
        """滾動頁面以觸發更多內容加載"""
        try:
            # 滾動幾次以觸發影片加載
            for i in range(3):
                await page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
                await asyncio.sleep(1)
                await page.evaluate('window.scrollTo(0, 0)')
                await asyncio.sleep(1)
        except Exception as e:
            print(f"⚠️  滾動錯誤: {e}")
    
    async def _try_load_more(self, page, max_videos):
        """嘗試點擊加載更多按鈕"""
        try:
            # 尋找並點擊加載更多按鈕
            load_more_selectors = [
                '[data-e2e="user-post-item-list"] button',
                'button[data-e2e="load-more"]',
                '.load-more-button'
            ]
            
            for selector in load_more_selectors:
                try:
                    button = await page.query_selector(selector)
                    if button:
                        await button.click()
                        print(f"🔄 點擊加載更多按鈕")
                        await asyncio.sleep(3)
                        break
                except:
                    continue
                    
        except Exception as e:
            print(f"⚠️  加載更多錯誤: {e}")
    
    async def _parse_api_responses(self, max_videos):
        """解析API響應中的影片數據"""
        videos = []
        
        for response in self.api_responses:
            try:
                data = response['data']
                
                # 檢查不同的數據結構
                if 'itemList' in data:
                    items = data['itemList']
                elif 'aweme_list' in data:
                    items = data['aweme_list']
                elif 'data' in data and isinstance(data['data'], list):
                    items = data['data']
                else:
                    continue
                
                for item in items:
                    if len(videos) >= max_videos:
                        break
                        
                    video = self._parse_video_item(item)
                    if video:
                        videos.append(video)
                        
            except Exception as e:
                print(f"⚠️  API響應解析錯誤: {e}")
        
        # 按創建時間排序，最新的在前
        videos.sort(key=lambda x: x.get('createTime', 0), reverse=True)
        return videos
    
    def _parse_video_item(self, item):
        """解析單個影片項目"""
        try:
            stats = item.get('stats', {})
            
            return {
                'aweme_id': item.get('id'),
                'desc': item.get('desc', ''),
                'createTime': item.get('createTime'),
                'statistics': {
                    'play_count': stats.get('playCount', 0),
                    'digg_count': stats.get('diggCount', 0), 
                    'comment_count': stats.get('commentCount', 0),
                    'share_count': stats.get('shareCount', 0)
                },
                'video_url': f"https://www.tiktok.com/@{self.user_data.get('uniqueId', 'unknown')}/video/{item.get('id')}",
                'cover_url': item.get('video', {}).get('cover', ''),
                'duration': item.get('video', {}).get('duration', 0)
            }
        except Exception as e:
            print(f"⚠️  影片項目解析錯誤: {e}")
            return None
    
    def save_data(self, data, username):
        """保存數據到JSON文件"""
        if data:
            filename = f'tiktok_data_{username}_{int(time.time())}.json'
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"💾 數據已保存到: {filename}")
            return filename
        return None

async def main():
    """主函數 - 測試爬蟲"""
    scraper = ImprovedTikTokScraper(headless=False, wait_time=5000)
    
    # 測試用戶列表
    test_users = ["ccxoksj", "mrbeast", "charlidamelio", "khaby.lame"]
    
    for username in test_users:
        print(f"\n{'='*60}")
        print(f"測試用戶: @{username}")
        print(f"{'='*60}")
        
        try:
            result = await scraper.scrape_user_videos(username, max_videos=5)
            
            if result and result['videos']:
                print(f"\n✅ 成功抓取 @{username}:")
                print(f"   粉絲數: {result['user']['followerCount']:,}")
                print(f"   影片數: {len(result['videos'])}")
                
                for i, video in enumerate(result['videos']):
                    stats = video['statistics']
                    print(f"   影片 {i+1}: {video['desc'][:40]}...")
                    print(f"     觀看: {stats['play_count']:,} | 點讚: {stats['digg_count']:,}")
                
                # 保存數據
                scraper.save_data(result, username)
                break  # 成功一個就停止
            else:
                print(f"❌ 未能獲取 @{username} 的影片數據")
                
        except Exception as e:
            print(f"❌ 測試失敗: {e}")
        
        await asyncio.sleep(3)  # 等待避免頻率限制

if __name__ == "__main__":
    asyncio.run(main())