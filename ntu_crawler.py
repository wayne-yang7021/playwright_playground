import asyncio
import pandas as pd
import re
from playwright.async_api import async_playwright


async def scrape_ntu_details(link, browser):
    """進入每個公告的詳細頁並擷取所有欄位內容"""
    page = await browser.new_page()
    await page.goto(link, timeout=20000)
    await page.wait_for_selector("table")

    details = {}
    # 抓所有列 (tr)
    rows = await page.query_selector_all("table tr")
    for row in rows:
        cells = await row.query_selector_all("td")
        if len(cells) == 2:
            key = (await cells[0].inner_text()).strip()
            value = (await cells[1].inner_text()).strip()
            details[key] = value

    await page.close()
    return details


async def scrape_ntu_announcements(start_page=1, end_page=None, target_categories=None):
    base_url = "https://ann.cc.ntu.edu.tw"
    all_data = []
    detail_data = []
    event_summary = []  # 🔹 專門存放「活動主旨、時間、地點」

    if isinstance(target_categories, str):
        target_categories = [target_categories]

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(base_url)

        page_num = 1
        while True:
            print(f"正在爬取第 {page_num} 頁")
            await page.wait_for_selector("table")

            tables = await page.query_selector_all("table")
            main_table = tables[0]
            rows = await main_table.query_selector_all("tr")

            for row in rows[1:]:
                cols = await row.query_selector_all("td")
                if len(cols) >= 6:
                    category = (await cols[0].inner_text()).strip()
                    unit = (await cols[1].inner_text()).strip()
                    title_tag = await cols[2].query_selector("a")

                    if title_tag:
                        title = (await title_tag.inner_text()).strip()
                        link = await title_tag.get_attribute("href")
                        if link and not link.startswith("http"):
                            link = base_url.rstrip("/") + "/" + link.lstrip("/")
                    else:
                        title = (await cols[2].inner_text()).strip()
                        link = ""

                    ann_date = (await cols[3].inner_text()).strip()
                    end_date = (await cols[4].inner_text()).strip()
                    views = (await cols[5].inner_text()).strip()

                    if target_categories and category not in target_categories:
                        continue

                    all_data.append([category, unit, title, link, ann_date, end_date, views])

                    # 進入詳細頁
                    if link:
                        print(f"🔎 進入詳細頁: {title}")
                        details = await scrape_ntu_details(link, browser)
                        details["公告主旨"] = title
                        details["公告連結"] = link
                        detail_data.append(details)

                        # 🔹 若有活動時間與活動地點，額外存進 event_summary
                        activity_time = details.get("活動時間") or details.get("活動日期")
                        activity_location = details.get("活動地點")
                        if activity_time and activity_location:
                            event_summary.append({
                                "公告主旨": title,
                                "活動時間": activity_time,
                                "活動地點": activity_location,
                                "公告連結": link
                            })

            # 頁碼偵測
            page_text = await page.inner_text("body")
            match = re.search(r"(\d+)\s*/\s*(\d+)", page_text)
            if match:
                current_page = int(match.group(1))
                total_pages = int(match.group(2))
                print(f"目前在第 {current_page} 頁 / 共 {total_pages} 頁")
            else:
                print("⚠️ 沒找到頁碼資訊")
                break

            if end_page and current_page >= end_page:
                print("✅ 已達指定頁數，結束爬取")
                break
            if current_page >= total_pages:
                print("✅ 已到最後一頁，結束爬取")
                break

            next_btn = await page.query_selector("a:has-text('下一頁')")
            if next_btn:
                await next_btn.click()
                await page.wait_for_timeout(1000)
                page_num += 1
            else:
                break

        await browser.close()

    # ✅ 輸出結果
    df_all = pd.DataFrame(all_data, columns=["種類", "單位", "公告主旨", "連結", "公告日期", "截止日期", "人氣"])
    df_all.to_csv("ntu_announcements_all.csv", index=False, encoding="utf-8-sig")

    df_details = pd.DataFrame(detail_data)
    df_details.to_csv("ntu_announcements_details.csv", index=False, encoding="utf-8-sig")

    df_event = pd.DataFrame(event_summary)
    df_event.to_csv("ntu_event_summary.csv", index=False, encoding="utf-8-sig")

    print(f"✅ 總共 {len(all_data)} 筆主頁公告")
    print(f"✅ 共擷取 {len(detail_data)} 筆詳細資料")
    print(f"✅ 找到 {len(event_summary)} 筆含活動地點的公告")
    print("🎉 已輸出 ntu_announcements_all.csv、ntu_announcements_details.csv、ntu_event_summary.csv")


if __name__ == "__main__":
    asyncio.run(scrape_ntu_announcements(
        start_page=1,
        end_page=1,  # ⚠️ 測試時建議先抓一頁；要全站可改成 None
        target_categories=["活動"]
    ))
