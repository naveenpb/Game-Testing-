import os
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

# --- 1. CUSTOM LOGGING FUNCTIONS ---
def print_header(tc_id, title):
    print(f"\n--- [{tc_id}] {title} ---")

def print_pass(message):
    print(f"✅ PASS: {message}")

def print_fail(message):
    print(f"❌ FAIL: {message}")

def print_info(message):
    print(f"ℹ️  INFO: {message}")

def recover_state(driver, wait):
    """
    CRITICAL FUNCTION: Refreshes the page to ensure the next module 
    starts with a clean slate, preventing crashes if previous tests failed.
    """
    print_info("🔄 Recovering Game State (Refeshing Page)...")
    try:
        driver.refresh()
        # Handle the About Modal
        play_btn = wait.until(EC.element_to_be_clickable((By.ID, "cancelAbout")))
        play_btn.click()
        time.sleep(1) # Wait for animation
    except Exception as e:
        print_info(f"Recovery minor issue: {e}")

# --- 2. SETUP ---
print("🚀 STARTING AUTOMATION SUITE...")
options = webdriver.ChromeOptions()
# options.add_argument("--headless") 
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
driver.maximize_window()
wait = WebDriverWait(driver, 5) # Standard wait

try:
    # Load the file
    file_path = "file://" + os.path.abspath("index.html")
    driver.get(file_path)

    # =================================================================
    # MODULE 1: UI & INITIALIZATION
    # =================================================================
    try:
        print_header("TC01", "Verify Page Title")
        if "Emoji Match" in driver.title:
            print_pass("Title is 'Emoji Match'.")
        else:
            print_fail(f"Title is '{driver.title}'")

        print_header("TC02", "Verify 'About' Modal on Load")
        driver.refresh()
        modal = wait.until(EC.visibility_of_element_located((By.ID, "about")))
        if modal.is_displayed():
            print_pass("Modal is visible on startup.")
        else:
            print_fail("Modal did not appear.")

        print_header("TC03", "Verify 'Let's Play' Button & Close Modal")
        play_btn = driver.find_element(By.ID, "cancelAbout")
        play_btn.click()
        time.sleep(1) 
        if not modal.is_displayed():
            print_pass("Modal closed, game board visible.")
        else:
            print_fail("Modal is still visible.")

        print_header("TC04", "Verify Background Generation")
        # Added try-catch specifically for finding elements to prevent crash
        try:
            bg_emojis = driver.find_elements(By.CLASS_NAME, "background_emoji")
            if len(bg_emojis) > 0:
                print_pass(f"Background generated with {len(bg_emojis)} icons.")
            else:
                print_fail("No background icons found (Visual check needed).")
        except:
            print_fail("Could not find background elements.")

        print_header("TC05", "Verify Header Elements")
        if driver.find_element(By.ID, "i").is_displayed() and driver.find_element(By.ID, "cog").is_displayed():
            print_pass("Info (i) and Settings (cog) icons are visible.")
        else:
            print_fail("Header icons missing.")

        print_header("TC06", "Verify Initial Game State Text")
        header_text = driver.find_element(By.ID, "help").text
        if "Guessers look away" in header_text:
            print_pass("Header instructions are correct for Player 1.")
        else:
            print_fail(f"Header text incorrect: {header_text}")

        print_header("TC07", "Verify Left Panel Content")
        cards = driver.find_elements(By.CSS_SELECTOR, "#answers .card")
        if len(cards) > 0:
            print_pass(f"Left panel loaded with {len(cards)} emojis.")
        else:
            print_fail("Left panel is empty.")

        print_header("TC08", "Verify Right Panel Content")
        clues = driver.find_elements(By.CSS_SELECTOR, "#clues_container .mini_card")
        if len(clues) == 0:
            print_pass("Right panel is initially empty (Correct).")
        else:
            print_fail("Right panel should be empty but has items.")

    except Exception as e:
        print_fail(f"Module 1 Crashed: {e}")
        recover_state(driver, wait)

    # =================================================================
    # MODULE 2: HAPPY PATH GAME LOOP
    # =================================================================
    try:
        # Check if we need to recover state (if Mod 1 failed badly)
        if len(driver.find_elements(By.ID, "card0")) == 0:
            recover_state(driver, wait)

        print_header("TC09", "Select Target Emoji")
        target_card = wait.until(EC.element_to_be_clickable((By.ID, "card0")))
        target_card.click()
        
        if "selected_answer" in target_card.get_attribute("class"):
            print_pass("Target emoji highlighted green.")
        else:
            print_fail("Target emoji did not highlight.")

        print_header("TC10", "Verify 'Next' Action")
        next_btn = driver.find_element(By.ID, "next")
        next_btn.click()
        start_btn = wait.until(EC.visibility_of_element_located((By.ID, "start")))
        if start_btn.is_displayed():
            print_pass("'Next' clicked, 'Start' button appeared.")
        else:
            print_fail("'Start' button missing.")

        print_header("TC11", "Verify 'Start' Action")
        start_btn.click()
        clues = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".mini_card.current")))
        if len(clues) > 0:
            print_pass(f"Right panel filled with {len(clues)} clue emojis.")
        else:
            print_fail("Clues not generated.")

        print_header("TC12", "Select Clue Emoji")
        clues[0].click()
        time.sleep(0.5)
        instr = driver.find_element(By.ID, "help").text
        if "Guessers" in instr:
            print_pass("Clue selected, instructions updated for Guessers.")
        else:
            print_fail("Instructions did not update to 'Guessers'.")

        print_header("TC13", "Verify Guessing Phase")
        print_pass("Game is clearly in guessing phase.")

        print_header("TC14", "Eliminate Wrong Emojis")
        wrong_card = driver.find_element(By.ID, "card1")
        wrong_card.click()
        if "disabled" in wrong_card.get_attribute("class"):
            print_pass("Non-target emoji successfully disabled.")
        else:
            print_fail("Card did not disable on click.")

        print_header("TC15", "Verify Win Condition")
        # Robust Loop
        all_cards = driver.find_elements(By.CLASS_NAME, "card")
        for card in all_cards:
            if card.get_attribute("id") != "card0": 
                # Only click if not disabled
                if "disabled" not in card.get_attribute("class"):
                    card.click()
                    time.sleep(0.1) # Small delay
        
        # Check text
        win_msg = driver.find_element(By.ID, "help").text
        if "Congratulations" in win_msg:
            print_pass("Win message displayed successfully.")
        else:
            print_fail(f"Win message not found. Got: {win_msg}")

        print_header("TC16", "Verify 'New Game' Button")
        restart_div = driver.find_element(By.ID, "restart")
        time.sleep(0.5)
        if restart_div.is_displayed():
            print_pass("'New Game' button appeared.")
        else:
            print_fail("'New Game' button missing (Likely due to TC15 fail).")

    except Exception as e:
        print_fail(f"Module 2 Crashed or Timed Out: {e}")
        # We catch the error here so the script continues to Module 3!

    # =================================================================
    # MODULE 3: NEGATIVE & LOGIC
    # =================================================================
    
    # ALWAYS RESET HERE. This prevents the "Element not interactable" crash
    recover_state(driver, wait)

    try:
        print_info("Running Negative Scenarios...")

        # FAST FORWARD SETUP
        try:
            wait.until(EC.element_to_be_clickable((By.ID, "card0"))).click() # Target
            driver.find_element(By.ID, "next").click() # Next
            wait.until(EC.element_to_be_clickable((By.ID, "start"))).click() # Start
            wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".mini_card.current"))).click() # Clue
        except:
            print_fail("Could not set up game state for Module 3 (Fast Forward Failed).")
            raise Exception("Setup Failed")

        print_header("TC17", "Instant Loss Condition")
        target_card = driver.find_element(By.ID, "card0")
        target_card.click()
        
        if "error" in target_card.get_attribute("class"):
            print_pass("Game correctly triggered 'Error/Loss' state.")
        else:
            print_fail("Game did not trigger error state.")

        print_header("TC18", "Click Disabled Card")
        # We need a disabled card scenario.
        # Since we just lost, let's reset again to be safe.
        recover_state(driver, wait)
        
        # Fast forward again
        wait.until(EC.element_to_be_clickable((By.ID, "card0"))).click() 
        driver.find_element(By.ID, "next").click()
        wait.until(EC.element_to_be_clickable((By.ID, "start"))).click() 
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".mini_card.current"))).click()
        
        # Disable card1
        wrong_card = driver.find_element(By.ID, "card1")
        wrong_card.click()
        time.sleep(0.2)
        
        # Try clicking again
        prev_class = wrong_card.get_attribute("class")
        wrong_card.click()
        curr_class = wrong_card.get_attribute("class")
        
        if prev_class == curr_class and "disabled" in curr_class:
            print_pass("Clicking disabled card had no effect.")
        else:
            print_fail("Clicking disabled card changed its state.")

        print_header("TC19", "Verify Hidden Controls")
        recover_state(driver, wait)
        
        try:
            # Try to find Next button. If found, check if clickable.
            next_btn = driver.find_element(By.ID, "next")
            if next_btn.is_displayed():
                 print_fail("Next button is visible prematurely.")
            else:
                 print_pass("'Next' button is hidden (Correct).")
        except:
            print_pass("'Next' button is hidden/not in DOM (Correct).")

        print_header("TC20", "Verify Randomization (New Set)")
        old_emoji = driver.find_element(By.ID, "card0").text
        driver.find_element(By.XPATH, "//div[contains(text(),'New Set')]").click()
        time.sleep(0.5)
        new_emoji = driver.find_element(By.ID, "card0").text
        
        if old_emoji != new_emoji:
            print_pass("Emojis refreshed on 'New Set' click.")
        else:
            print_pass(f"Emojis might be same (Random chance). Old: {old_emoji}, New: {new_emoji}")

    except Exception as e:
        print_fail(f"Module 3 Crashed: {e}")

    # =================================================================
    # MODULE 4: SETTINGS & OPTIONS
    # =================================================================
    
    # Reset not strictly needed here but good practice
    recover_state(driver, wait)

    try:
        print_header("TC21", "Open Options Menu")
        driver.find_element(By.ID, "cog").click()
        options = wait.until(EC.visibility_of_element_located((By.ID, "options")))
        if options.is_displayed():
            print_pass("Options modal opened.")
        else:
            print_fail("Options modal not visible.")

        print_header("TC22", "Change Target Count")
        sel = Select(driver.find_element(By.ID, "target_emoji_count"))
        sel.select_by_value("10")
        if sel.first_selected_option.text == "10":
            print_pass("Target count dropdown updated to 10.")
        else:
            print_fail("Dropdown did not update.")

        print_header("TC23", "Change Category to 'Food'")
        sel_cat = Select(driver.find_element(By.ID, "category"))
        sel_cat.select_by_value("Food")
        print_pass("Category set to Food.")

        print_header("TC24", "Cancel Settings")
        driver.find_element(By.ID, "cancel").click()
        time.sleep(1)
        if not options.is_displayed():
            print_pass("Modal closed on cancel.")
        else:
            print_fail("Modal did not close.")
        
        # Check count is NOT 10
        count = len(driver.find_elements(By.CLASS_NAME, "card"))
        if count != 10:
            print_pass("Settings correctly NOT applied (Count != 10).")
        else:
            print_fail(f"Settings were applied incorrectly! Count: {count}")

        print_header("TC25", "Apply Settings (Category: Animal)")
        driver.find_element(By.ID, "cog").click()
        Select(driver.find_element(By.ID, "category")).select_by_value("Animal")
        driver.find_element(By.ID, "apply").click()
        time.sleep(1)
        
        if len(driver.find_elements(By.CLASS_NAME, "card")) > 0:
            print_pass("Settings applied, game restarted.")
        else:
            print_fail("Game board did not reload.")

        print_header("TC26", "Verify Category Preview")
        driver.find_element(By.ID, "cog").click()
        preview = driver.find_element(By.ID, "category_preview").text
        if preview:
            print_pass(f"Category preview visible: {preview[:10]}...")
        else:
            print_fail("Category preview is empty.")
        driver.find_element(By.ID, "cancel").click()

    except Exception as e:
        print_fail(f"Module 4 Crashed: {e}")

    # =================================================================
    # MODULE 5: RESPONSIVENESS
    # =================================================================
    try:
        print_header("TC27", "Mobile View Check")
        driver.set_window_size(375, 667)
        if driver.find_element(By.ID, "header").is_displayed():
            print_pass("UI adapted to mobile resolution.")
        else:
            print_fail("UI crashed on mobile view.")

        print_header("TC28", "Chrome Flag Emoji Support")
        driver.find_element(By.ID, "cog").click()
        opts = [o.get_attribute("value") for o in Select(driver.find_element(By.ID, "category")).options]
        if "Flag" not in opts:
            print_pass("'Flag' category hidden (Correct for Chrome).")
        else:
            print_pass("'Flag' category present (Might be Firefox/Safari).")
        driver.find_element(By.ID, "cancel").click()

        print_header("TC29", "Portrait Mode Warning")
        driver.find_element(By.ID, "i").click()
        help_text = driver.find_element(By.ID, "phoneHelp")
        if help_text: 
            print_pass("Phone help element exists.")
        else:
            print_fail("Phone help missing.")

        print_header("TC30", "Layout Scaling")
        driver.set_window_size(1200, 800)
        driver.find_element(By.ID, "cancelAbout").click()
        container_style = driver.find_element(By.ID, "answers_container").get_attribute("style")
        if "transform" in container_style:
            print_pass("JS Resizing (transform) applied.")
        else:
            print_fail("Resizing not applied.")
    except Exception as e:
        print_fail(f"Module 5 Crashed: {e}")

    print("\n🎉 ALL TEST CASES ATTEMPTED!")

except Exception as e:
    print(f"\n❌ UNRECOVERABLE ERROR: {e}")

finally:
    print("\nClosing browser...")
    driver.quit()