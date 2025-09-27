import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

# The URL to scrape
url = 'https://www.fantasyfootballhub.co.uk/opta'

# --- 1. SELENIUM SETUP AND PAGE LOAD ---
# ... (Selenium setup code is the same as before) ...
print("Starting up Chrome browser to load dynamic content...")

service = Service(ChromeDriverManager().install())
options = webdriver.ChromeOptions()
options.add_argument('--headless')  # Run invisibly to speed things up
options.add_argument('--no-sandbox')
options.add_argument('--disable-dev-shm-usage')
driver = webdriver.Chrome(service=service, options=options)

try:
    driver.get(url)

    # Add Logic to Handle the Cookie/Privacy Banner
    print("Checking for cookie banner...")
    try:
        accept_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Accept All')]"))
        )
        accept_button.click()
        print("Cookie banner accepted.")
        time.sleep(1)
    except Exception:
        print("No cookie banner found or already dismissed.")
        pass

    # WAIT for data to be populated
    print("Waiting for data to load...")
    WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, 'table.data-table.opta tbody tr td:nth-child(2)'))
    )
    time.sleep(2)  # Hard delay

    print("Data loaded. Extracting HTML...")
    html_content = driver.page_source
    soup = BeautifulSoup(html_content, 'html.parser')

    # --- 2. BEAUTIFUL SOUP SCRAPING LOGIC ---
    table = soup.select_one('table.data-table.opta')
    player_list = []

    if table:
        # --- NEW ROBUST HEADER EXTRACTION ---
        header_row = table.find('tr', {'class': 'opta_secondrow'})

        # Simpler extraction: find all <th>s and grab the text directly
        # The list comprehension is used to get the text, but the name is NOT inside a 'sort-column'
        column_headers = []
        for th in header_row.find_all('th'):
            # Try to find the inner span text first (for sortable columns)
            span_text = th.find('span', {'class': 'sort-column'})
            if span_text:
                column_headers.append(span_text.text.strip())
            else:
                # If no span, just take the raw th text (like the Name column)
                column_headers.append(th.text.strip())

        # Final cleanup: Remove any blank or irrelevant headers that might have been picked up
        column_headers = [h for h in column_headers if h != '']

        # Find all rows and filter them based on the now-confirmed header count
        expected_cells = len(column_headers)
        all_rows = table.select('tr')
        rows = [row for row in all_rows if len(row.find_all('td')) == expected_cells]

        # Loop through the rows to extract data
        for row in rows:
            cells = row.find_all('td')

            if len(cells) == expected_cells:  # Should always be true due to filtering
                try:
                    row_data = []

                    # 1. Extract Player Name (Index 0)
                    # The Name is the only cell that is NOT a statistic, so it must be handled separately
                    name_cell = cells[0].find('a', {'class': 'player-name'})
                    name = name_cell.text.strip() if name_cell else "N/A"
                    row_data.append(name)

                    # 2. Extract Stats (Index 1 onwards)
                    stats_cells = cells[1:]

                    for cell in stats_cells:
                        # ... (Stat extraction and conversion logic is correct) ...
                        if cell.find('svg', {'class': 'lockicon'}):
                            row_data.append(None)
                        else:
                            text_value = cell.text.strip().replace(',', '')  # Remove commas for clean conversion

                            if '.' in text_value and text_value.replace('.', '', 1).isdigit():
                                row_data.append(float(text_value))
                            elif text_value.isdigit():
                                row_data.append(int(text_value))
                            else:
                                row_data.append(text_value)

                    player_data = dict(zip(column_headers, row_data))
                    player_list.append(player_data)

                except Exception as e:
                    # print(f"Skipping malformed row due to error: {e}")
                    continue

        # 3. Convert the list of dictionaries into a Pandas DataFrame
        df = pd.DataFrame(player_list)

        # 4. Print the DataFrame
        print(df)

    else:
        print("Could not find the table on the page.")

finally:
    driver.quit()
    print("Browser closed. Process finished.")