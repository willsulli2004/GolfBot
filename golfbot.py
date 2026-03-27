import random
import time
import os
import logging

from enum import Enum
from datetime import datetime
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
import undetected_chromedriver as uc
from fake_useragent import UserAgent


DEBUG = False
#variables to change 
username = ""
password = ""
# format date as MM/DD/YYYY
date = ""
players = ""
course_name = "Red Rock CC - Mountain"  # Change to "Red Rock CC - Mountain" or "Red Rock CC - Arroyo" for the other course
acceptable_times = [ #put times you would like to golf # mountain course is intervals of 10 minutes, arroyo 8
    "6:00 AM",
    "6:10 AM", 
    "6:20 AM",
    "6:30 AM",
    "6:40 AM",
    "6:50 AM",
    "7:00 AM",
    "7:10 AM",
    "7:20 AM",
    "7:30 AM",
    "7:40 AM",
    "7:50 AM",
    "8:00 AM",
    "10:20 AM",
    "11:40 AM"


]

#state tracking enum class
class PageState(Enum):
    UNKNOWN = "unknown"
    READY_START = "ready_start"
    RRUNLOGGED = "unlogged"
    RRLOGGED = "logged"
    BOOKING_FORM = "booking_form"
    TIME_SELECTION = "time_selection"
    OPTIONS = "options"
    TEETIME_ADJUST = "teetime_adjust"
    CHECKOUT = "checkout"
    CONFIRMATION = "confirmation"
    ERROR = "error"



#logging logic
def setup_logging():
    """
    This function sets up our logging system.
    """
    
    # 1. Create a folder called "logs" to store our log files
    script_dir = os.path.dirname(os.path.abspath(__file__))  # Gets the folder where our script is
    logs_dir = os.path.join(script_dir, "logs")              # Creates path to "logs" folder
    os.makedirs(logs_dir, exist_ok=True)                     # Creates the folder if it doesn't exist
    
    # 2. Create a unique filename with current date and time
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")     # Format: 20250602_143022
    log_filename = os.path.join(logs_dir, f"golf_bot_{timestamp}.log")
    
    # 3. Configure how our logging will work
    logging.basicConfig(
        level=logging.INFO,        # What level of messages to record (INFO and above)
        format='%(asctime)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s',
        handlers=[
            logging.FileHandler(log_filename),  # Write to file
            logging.StreamHandler()             # Also show in console
        ]
    )
    
    # 4. Create our logger object
    logger = logging.getLogger(__name__)
    logger.info(f"Logging initialized. Log file: {log_filename}")
    return logger

def log_step_start(step_name):
    """
    Creates a clear visual separator when starting a major step.
    Makes it easy to see where each phase begins in the log file.
    """
    logger.info(f"="*50)
    logger.info(f"STARTING: {step_name}")
    logger.info(f"="*50)

def log_step_success(step_name):
    """
    Clearly marks when a step completed successfully.
    The ✓ symbol makes it easy to scan for successes.
    """
    logger.info(f"✓ SUCCESS: {step_name} completed successfully")

def log_step_error(step_name, error):
    """
    Clearly marks when a step failed.
    The ✗ symbol makes it easy to scan for problems.
    """
    logger.error(f"✗ ERROR in {step_name}: {str(error)}")

def take_debug_screenshot(driver, step_name):
    """
    Takes a screenshot when something goes wrong.
    This lets you see exactly what the browser looked like when the error happened.
    
    Args:
        driver: Your Selenium webdriver
        step_name: A descriptive name for what step failed (like "login_error" or "form_fill_error")
    """
    try:
        # 1. Create a folder for debug screenshots
        script_dir = os.path.dirname(os.path.abspath(__file__))
        screenshots_dir = os.path.join(script_dir, "debug_screenshots")
        os.makedirs(screenshots_dir, exist_ok=True)
        
        # 2. Create a unique filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_path = os.path.join(screenshots_dir, f"{step_name}_{timestamp}.png")
        
        # 3. Take the actual screenshot
        driver.save_screenshot(screenshot_path)
        logger.info(f"Debug screenshot saved: {screenshot_path}")
        
    except Exception as e:
        # If screenshot fails, log it but don't crash the whole program
        logger.warning(f"Failed to take debug screenshot: {e}")




def detect_current_page(driver):

    try:
        #check for Red Rock not logged
        if driver.find_elements(By.ID, "lgUserName"):
            return PageState.RRUNLOGGED
        
        if driver.find_elements(By.ID, "it69"):
            return PageState.RRLOGGED
        
        if driver.find_elements(By.CSS_SELECTOR, "form[name='preSearchForm']"):
            return PageState.BOOKING_FORM
        
        if driver.find_elements(By.ID, "addToCartBtn"):
            return PageState.OPTIONS
        
        if driver.find_elements(By.CSS_SELECTOR, "div.search-result-data"):
            return PageState.TIME_SELECTION
        
        if driver.find_elements(By.ID, "buyTeeTime"):
            return PageState.CHECKOUT
        
        if driver.find_elements(By.ID, "bottomFinishBtn"):
            return PageState.CONFIRMATION
        
        if driver.find_elements(By.CSS_SELECTOR, "button[data-ng-click='ec.onYesClick()']"):
            return PageState.TEETIME_ADJUST

        logger.warning(f"Could not detect page. URL: {driver.current_url}")
        return PageState.UNKNOWN
    
    except Exception as e:
        logger.error(f"Error detecting page: {e}")
        return PageState.ERROR

def create_driver():
    log_step_start("Driver Creation")
    # Generate random user agent
    logger.info("Generating user agent")
    ua = UserAgent()
    user_agent = ua.random
    
    # Chrome options for stealth
    logger.info("Configuring Driver Options")
    options = Options()
    options.add_argument(f'--user-agent={user_agent}')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--disable-extensions')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    # Randomize window size
    width = random.randint(1200, 1920)
    height = random.randint(800, 1080)
    options.add_argument(f'--window-size={width},{height}')
    
    # Create driver
    log_step_success("Driver Created!")
    driver = uc.Chrome(options=options, version_main=136)
    
    # Additional stealth measures
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def warm_up_session(driver):
    """Visit Google first to establish normal browsing pattern"""
    log_step_start("Warmup Session")
    logger.info("Starting chrome")
    driver.get("https://www.google.com")
    time.sleep(1)
    
    # Simulate some human behavior
    logger.info("Using search box")
    search_box = driver.find_element("name", "q")
    search_box.send_keys("golf courses near me")
    time.sleep(1)
    search_box.clear()
    log_step_success("Warmup Session")
   

# Create the logger (this happens once when the script starts)
logger = setup_logging()

# Initialize
driver = create_driver()
wait = WebDriverWait(driver, 10)
warm_up_session(driver)

def Handle_READYSTART(driver):
    try:    
        #navigate to golf booking site
        logger.info("Navigating to RedRock site")
        driver.get("https://www.redrockcountryclub.com/")
        return detect_current_page(driver)

    except Exception as e:
        logger.error(f"Error in Startup: {e}")
        return detect_current_page(driver)  # Still check where we ended up

def Handle_RRUNLOGGED(driver):
    try:
        # Wait for the page to fully load
        wait = WebDriverWait(driver, 10)
        
        # Find username field and enter it
        username_field = wait.until(EC.presence_of_element_located((By.ID, "lgUserName")))
        username_field.clear()  # Clear any existing text
        username_field.send_keys(username)
        logger.info("Entered Username")

        # Find password field and enter it
        password_field = driver.find_element(By.ID, "lgPassword")
        password_field.clear()  # Clear any existing text
        password_field.send_keys(password)
        logger.info("Entered Password")

        # Find the login button
        login_button = wait.until(EC.presence_of_element_located((By.ID, "lgLoginButton")))
        
        # Method 1: Scroll the button into view
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", login_button)
        time.sleep(1)  # Give it a moment to scroll
        
        # Method 2: Try multiple click approaches
        click_successful = False
        
        # Try 1: Regular click after ensuring element is clickable
        try:
            clickable_button = wait.until(EC.element_to_be_clickable((By.ID, "lgLoginButton")))
            clickable_button.click()
            click_successful = True
            logger.info("Login button clicked successfully (method 1)")
        except Exception as e1:
            logger.warning(f"Method 1 failed: {e1}")
            
        # Try 2: JavaScript click if regular click failed
        if not click_successful:
            try:
                driver.execute_script("arguments[0].click();", login_button)
                click_successful = True
                logger.info("Login button clicked successfully (method 2 - JavaScript)")
            except Exception as e2:
                logger.warning(f"Method 2 failed: {e2}")
        
        # Try 3: ActionChains click if JavaScript failed
        if not click_successful:
            try:
                actions = ActionChains(driver)
                actions.move_to_element(login_button).click().perform()
                click_successful = True
                logger.info("Login button clicked successfully (method 3 - ActionChains)")
            except Exception as e3:
                logger.warning(f"Method 3 failed: {e3}")
        
        # Try 4: Submit the form directly if all clicks failed
        if not click_successful:
            try:
                # Find the form and submit it directly
                form = driver.find_element(By.XPATH, "//form[contains(@action, 'login') or contains(@name, 'login')]")
                form.submit()
                click_successful = True
                logger.info("Form submitted successfully (method 4 - direct submit)")
            except Exception as e4:
                logger.warning(f"Method 4 failed: {e4}")
        
        # Try 5: Press Enter on password field if form submit failed
        if not click_successful:
            try:
                password_field.send_keys(Keys.RETURN)
                click_successful = True
                logger.info("Login submitted successfully (method 5 - Enter key)")
            except Exception as e5:
                logger.warning(f"Method 5 failed: {e5}")
        
        if not click_successful:
            logger.error("All login methods failed")
            take_debug_screenshot(driver, "login_all_methods_failed")
            return PageState.ERROR
        
        # Wait for login to process
        time.sleep(2)
        
        # Check if login was successful by looking for elements that appear after login
        try:
            # Wait for a post-login element to appear (adjust selector as needed)
            wait.until(EC.presence_of_element_located((By.ID, "it69")))
            logger.info("Login successful - detected post-login element")
        except:
            # If we can't detect post-login element, still proceed
            logger.info("Login submitted - proceeding to detect current page")
        
        return detect_current_page(driver)

    except Exception as e:
        logger.error(f"Error in RedRock login: {e}")
        take_debug_screenshot(driver, "login_error")
        return detect_current_page(driver)  # Still check where we ended up
 
def Handle_RRLOGGED(driver):
    try:
        #find the Golf main menu item
        golf_menu = driver.find_element(By.ID, "it41")

        # Create action chain to hover over the Golf menu
        actions = ActionChains(driver)
        actions.move_to_element(golf_menu).perform()

        # Wait for dropdown to appear
        time.sleep(1)

        # Now find and click the Make a Tee Time link
        tee_time_link = driver.find_element(By.XPATH, "//tr[@id='it64']/td/a")
        tee_time_link.click()
        logger.info("Navigating to booking site...")
        
        time.sleep(3)
        return detect_current_page(driver)

    except Exception as e:
        logger.error(f"Error in Navagating to booking: {e}")
        return detect_current_page(driver)  # Still check where we ended up

def Handle_BOOKINGFORM(driver, date_string, players_count, course_name, info):
    try:
        log_step_start("Filling Booking Form")
        take_debug_screenshot(driver, "Filling Booking Form")
        # Wait for page to load
        wait = WebDriverWait(driver, 10)
        wait.until(EC.presence_of_element_located((By.ID, "dateInput")))
        
        # Fill player count
        logger.info("Selecting player count...")
        player_count = driver.find_element(By.ID, "pc")
        player_dropdown = Select(player_count)
        player_dropdown.select_by_visible_text(players_count)
        logger.info("Player count selected")
        
        # Select course
        logger.info("Selecting course...")
        if course_name == "Red Rock CC - Mountain":
            course_index = 0
        elif course_name == "Red Rock CC - Arroyo":
            course_index = 1
        else:
            course_index = 0
            
        checkboxes = driver.find_elements(By.XPATH, "//legend[contains(text(), 'Courses')]/following-sibling::div//input[@type='checkbox']")
        if checkboxes and course_index < len(checkboxes):
            checkboxes[course_index].click()
        logger.info("Course selected")

        # Try to fill date (basic approach)
        try:
            logger.info("Attempting to fill date...")
            date_select = driver.find_element(By.ID, "dateInput")
            date_select.clear()
            date_select.send_keys(date_string)
            date_select.send_keys(Keys.TAB)
            logger.info("Date filled successfully")
            info = True  # Date successfully filled
        except Exception as date_error:
            logger.warning(f"Could not fill date on booking form: {date_error}")
            logger.info("Will fill date on time selection page instead")
            info = False  # Date not filled, will try later

        # Click search button
        search_button = wait.until(EC.element_to_be_clickable((By.XPATH, "/html/body/div[3]/div[2]/div[2]/ui-view/div/div/div/div[2]/div[2]/form/div/div/div/button")))
        search_button.click()
        logger.info("Searching")

        time.sleep(2)
        return detect_current_page(driver), info  # Return both state and info status

    except Exception as e:
        logger.error(f"Error in Booking Form: {e}")
        # Even if there's an error, try to search anyway
        try:
            search_button = wait.until(EC.element_to_be_clickable((By.XPATH, "/html/body/div[3]/div[2]/div[2]/ui-view/div/div/div/div[2]/div[2]/form/div/div/div/button")))
            search_button.click()
            logger.info("Searching after error")
        except:
            pass
        return detect_current_page(driver), False  # Return error state, date not filled

def Handle_TIME_SELECTION(driver, info):
    import time
    try:
        # Only fill date if it wasn't filled successfully on the booking form
        if info == False:
            log_step_start("Filling Date - Secondary Method")
            logger.info("Date was not filled on booking form, filling it now...")
            
            # Wait for the page to finish loading first
            wait = WebDriverWait(driver, 10)

            # Wait for the loading to complete (look for the loading indicator to disappear)
            try:
                wait.until(EC.invisibility_of_element_located((By.CLASS_NAME, "loading-indicator")))
            except:
                pass  # Continue if loading indicator not found

            # Also wait a bit more for Angular to settle
            time.sleep(2)

            # Now try to interact with the date picker
            date_picker = wait.until(EC.element_to_be_clickable((By.ID, "pickerDate")))
            date_picker.click()  # Click first to focus
            logger.info("Date Picker Clicked")
            time.sleep(2)
            
            # Parse your date to get day, month, year
            from datetime import datetime
            date_obj = datetime.strptime(date, "%m/%d/%Y")
            target_day = date_obj.day
            target_month = date_obj.month - 1  # JavaScript months are 0-indexed
            target_year = date_obj.year

            logger.info(f"Looking for day {target_day} in month {target_month} of year {target_year}")

            # Click the specific day in the calendar
            day_selector = f"//td[@data-handler='selectDay'][@data-month='{target_month}'][@data-year='{target_year}']//a[text()='{target_day}']"
            target_day_element = wait.until(EC.element_to_be_clickable((By.XPATH, day_selector)))
            target_day_element.click()
            logger.info(f"Selected day {target_day} from calendar")
            info = True  # Date now successfully filled
        else:
            logger.info("Date was already filled on booking form, skipping secondary date fill")

        log_step_start("Selecting Tee Time")
        # Wait till page is fully loaded
        time.sleep(1)
        take_debug_screenshot(driver, "Available Times")
        wait = WebDriverWait(driver, 10)
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "span.time")))
        
        # Collect all available tee times
        logger.info("Collecting available times")
        available_times = []
        time_elements = driver.find_elements(By.CSS_SELECTOR, "span.time")
        view_buttons = driver.find_elements(By.CSS_SELECTOR, "button.primary-btn")

        # Create a mapping of tee times to their corresponding "View" buttons
        tee_time_buttons = {}
        for i in range(len(time_elements)):
            time_text = time_elements[i].text.strip()
            available_times.append(time_text)
            tee_time_buttons[time_text] = view_buttons[i]
        
        logger.info(f"Available times: {available_times}")
        
        # Find the first acceptable time that is available
        logger.info("Selecting matching times")
        selected_time = None
        for times in acceptable_times:
            if times in available_times:
                selected_time = times
                break

        # Click the View button for the selected time
        if selected_time:
            time.sleep(1)
            tee_time_buttons[selected_time].click()
            logger.info(f"Selected time: {selected_time}")
        else:
            logger.warning("No acceptable tee times found")
            logger.info(f"Acceptable times: {acceptable_times}")
            logger.info(f"Available times: {available_times}")

        time.sleep(1)
        return detect_current_page(driver), info  # Return both state and updated info status

    except Exception as e:
        logger.error(f"Error in Time Selection: {e}")
        return detect_current_page(driver), info  # Return current info status

def Handle_OPTIONS(driver):
    try:
        # Wait for the "Choose Option(s)" modal to appear
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".select-pricing-modal")))
        time.sleep(1)  
        # Click the Continue button
        continue_button = wait.until(EC.element_to_be_clickable((By.ID, "addToCartBtn")))
        continue_button.click()
        time.sleep(2)
        return detect_current_page(driver)

    except Exception as e:
        logger.error(f"Error in Options: {e}")
        return detect_current_page(driver)  # Still check where we ended up

def Handle_CHECKOUT(driver):
    try:
        wait.until(EC.element_to_be_clickable((By.ID, "buyTeeTime")))
        final_button = driver.find_element(By.ID, "buyTeeTime")
        if(DEBUG == False):
            final_button.click()
        logger.info("Final button clicked")
        time.sleep(2)
        return detect_current_page(driver)

    except Exception as e:
        logger.error(f"Error in Checkout: {e}")
        return detect_current_page(driver)  # Still check where we ended up

def Handle_CONFORMATION(driver):
    try:
        wait.until(EC.element_to_be_clickable((By.ID, "bottomFinishBtn")))
        #time.sleep(10)
        finish_button = driver.find_element(By.ID, "bottomFinishBtn")
        if(DEBUG == False):
            finish_button.click()
        logger.info("Time booked!")
        
        take_debug_screenshot(driver, "Tee Time")
        
        time.sleep(2)
        return detect_current_page(driver)

    except Exception as e:
        logger.error(f"Error in Checkout: {e}")
        return detect_current_page(driver)  # Still check where we ended up

def run_golf_bot():
    """Main function that runs the golf booking bot using state machine logic"""
    
    # Initialize tracking variables
    current_state = PageState.READY_START
    information_filled = False
    max_attempts = 50  # Prevent infinite loops
    attempts = 0
    
    logger.info("="*60)
    logger.info("STARTING GOLF BOT")
    logger.info("="*60)
    
    try:
        # Remove CONFIRMATION from exit condition so it can be processed
        while current_state not in [PageState.ERROR] and attempts < max_attempts:
            logger.info(f"Current state: {current_state} (Attempt {attempts + 1}) - Date filled: {information_filled}")
            attempts += 1
            
            # State machine - call appropriate handler based on current state
            if current_state == PageState.READY_START:
                current_state = Handle_READYSTART(driver)
                
            elif current_state == PageState.RRUNLOGGED:
                current_state = Handle_RRUNLOGGED(driver)
                
            elif current_state == PageState.RRLOGGED:
                current_state = Handle_RRLOGGED(driver)
                
            elif current_state == PageState.BOOKING_FORM:
                current_state, information_filled = Handle_BOOKINGFORM(driver, date, players, course_name, information_filled)
                
            elif current_state == PageState.TIME_SELECTION:
                current_state, information_filled = Handle_TIME_SELECTION(driver, information_filled)
                
            elif current_state == PageState.OPTIONS:
                current_state = Handle_OPTIONS(driver)
                
            elif current_state == PageState.TEETIME_ADJUST:
                # Accept any tee time adjustment
                logger.info("Tee time adjustment detected - accepting alternative time")
                try:
                    yes_button = driver.find_element(By.XPATH, "//button[contains(@data-ng-click, 'onYesClick')]")
                    yes_button.click()
                    time.sleep(2)
                    current_state = detect_current_page(driver)
                except Exception as e:
                    logger.error(f"Error handling tee time adjustment: {e}")
                    current_state = PageState.ERROR
                
            elif current_state == PageState.CHECKOUT:
                current_state = Handle_CHECKOUT(driver)
                
            elif current_state == PageState.CONFIRMATION:
                # Handle the final confirmation and finish button
                current_state = Handle_CONFORMATION(driver)
                
                # Check if we successfully completed the booking
                if current_state == PageState.CONFIRMATION:
                    # Still on confirmation page - booking is complete
                    logger.info("="*60)
                    logger.info("✓ SUCCESS: Tee time successfully booked!")
                    logger.info("="*60)
                    break
                
            elif current_state == PageState.UNKNOWN:
                logger.error("Unknown page detected - taking screenshot for debugging")
                take_debug_screenshot(driver, "unknown_page_error")
                logger.error(f"Current URL: {driver.current_url}")
                break
                
            else:
                logger.error(f"Unhandled state: {current_state}")
                take_debug_screenshot(driver, f"unhandled_state_{current_state}")
                break
            
            # Add small delay between state transitions
            time.sleep(1)
        
        # Check final result if we exited the loop for other reasons
        if attempts >= max_attempts:
            logger.error("Bot stopped - maximum attempts reached")
            take_debug_screenshot(driver, "max_attempts_reached")
        elif current_state == PageState.ERROR:
            logger.error(f"Bot stopped due to error state")
            take_debug_screenshot(driver, f"error_state")
        elif current_state not in [PageState.CONFIRMATION]:
            logger.error(f"Bot stopped in unexpected state: {current_state}")
            take_debug_screenshot(driver, f"stopped_in_state_{current_state}")
            
    except Exception as e:
        logger.error(f"Fatal error in main bot loop: {e}")
        take_debug_screenshot(driver, "fatal_error")
    
    finally:
        logger.info("Cleaning up and closing browser")
        try:
            driver.quit()
        except:
            pass

# Add this at the very end of your file to actually run the bot
if __name__ == "__main__":
    try:
        run_golf_bot()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
        try:
            driver.quit()
        except:
            pass
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        try:
            driver.quit()
        except:
            pass
    
