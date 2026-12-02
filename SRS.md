# DAILY SALES MANAGER
## Complete Website Project Description & Software Requirements Specification

**Project Type:** Cloud-based Daily Sales Management Web Application  
**Primary User:** Shop Assistant (Single User)  
**Primary Purpose:** Recording daily customer purchases, automatically calculating sales and cash balances, and generating a final daily sales report as a PDF.

---

# 1. PROJECT OVERVIEW

Daily Sales Manager is a simple, lightweight web application designed to help a shop assistant record customer purchases throughout the day and generate an accurate daily sales statement.

The application replaces the traditional manual method of recording purchases and calculating daily cash collections.

The shop assistant can select products from a predefined product catalogue, enter quantities, select the payment method (Cash or GPay), and save each purchase.

The application automatically calculates:
- Total sales for the day.
- Total GPay collections.
- Total cash sales.
- Opening cash balance.
- Cash available in the shop.
- Cash paid to the owner.
- Final closing cash balance.

At the end of the day, the user submits the sales information, enters the necessary cash details, and generates a printable PDF bill.

The application should be extremely simple and easy to operate, especially for someone with limited experience using digital applications.

## Main Objective

To minimize manual work, reduce calculation errors, make daily purchase recording faster, and generate a clear and accurate daily sales report.

## Core Design Principles

1. Simplicity over complexity.
2. Large and easily identifiable buttons.
3. Minimal typing.
4. Automatic calculations wherever possible.
5. Immediate saving of purchase records.
6. Protection against accidental deletion and submission.
7. No unnecessary financial or analytical features.
8. Minimum possible hosting and storage costs.
9. Reliable access from anywhere through the internet.

---

# 2. USER AND AUTHENTICATION

The application is currently intended for only one user: the shop assistant.

## 2.1 Login Page

Create a simple login page containing only:

- Username
- Password
- Login button

## 2.2 Authentication Requirements

- Username and password are created during application setup.
- No public registration page.
- No OTP verification.
- No email confirmation.
- No phone number verification.
- No additional confirmation procedures.
- Successful authentication redirects to the main dashboard.
- Invalid credentials display a simple error message.
- The password must be stored securely using password hashing.
- The login session should remain active until logout or session expiration.

There is no requirement for multiple user accounts or role management.

---

# 3. MAIN DASHBOARD

The dashboard is the primary working interface.

It should display the current date and all purchase records belonging to the current working day.

## 3.1 Dashboard Components

### A. Header
- Application name/logo.
- Current date.
- Logout option.

### B. Daily Summary

Display the following information:

- Total sales.
- Total cash sales.
- Total GPay sales.
- Number of purchase entries.

These values should update automatically whenever purchases are added, edited, or deleted.

### C. Purchase List

Display all purchases recorded during the current day.

Each entry should contain:

- Product name.
- Unit price.
- Quantity.
- Payment method.
- Total amount.
- Delete option.

Example:

| Product | Price | Quantity | Payment | Amount |
|---|---:|---:|---|---:|
| Product A | ₹50 | 2 | Cash | ₹100 |
| Product B | ₹100 | 1 | GPay | ₹100 |
| Product C | ₹30 | 3 | Cash | ₹90 |

### D. Main Actions

The dashboard should contain clearly visible buttons:

1. Add Purchase.
2. Manage Products.
3. Submit Day.

The Submit Day button should be visually distinguishable because it finalizes the day's work.

## 3.2 Dashboard Behaviour

- Display only the active day's purchases.
- Automatically display the correct date.
- Previously saved purchases must remain visible after closing and reopening the website.
- All purchases must be saved to the database.
- Do not depend on browser memory or temporary client-side storage.
- Dashboard calculations should update immediately.
- Once the day is submitted, the purchase list becomes read-only.

---

# 4. PRODUCT MANAGEMENT

A separate section must be available to manage the product catalogue.

The shop already has product information, including product names and prices. These details should be registered in the application so that the assistant does not need to type them for every purchase.

## 4.1 Product Information

Each product must contain:

- Product ID.
- Product name.
- Product price.

Product categories are optional and not required for the initial version.

## 4.2 Add Product

Provide an Add Product option.

The form should contain:

- Product name.
- Product price.
- Save button.

Validation:
- Product name cannot be empty.
- Product price must be a valid positive amount.
- Avoid duplicate product names where possible.
- Display a success message after saving.

## 4.3 View Products

Display all registered products in a simple list or table.

Each entry should show:
- Product name.
- Price.
- Delete option.

## 4.4 Delete Product

Allow the user to delete products that are no longer needed.

Before deletion, show a confirmation message:

"Are you sure you want to delete this product?"

Deleting a product must not delete or modify any previously recorded purchase.

Product details used in an existing purchase should remain preserved as a snapshot of the original product name and price.

A deleted product should no longer appear in the Add Purchase selection list.

---

# 5. ADD PURCHASE FUNCTIONALITY

This is the most frequently used feature.

Whenever a customer purchases something from the shop, the assistant should be able to record the purchase quickly.

## 5.1 Purchase Form

The form should contain:

1. Product selection.
2. Price.
3. Quantity.
4. Payment method.
5. Add button.

## 5.2 Product Selection

- Display registered products in a dropdown or searchable selection list.
- The assistant selects the purchased product.
- Automatically retrieve and display its registered price.
- The assistant should not need to manually type the product name or price.

## 5.3 Quantity

- Allow the user to enter the purchased quantity.
- Quantity must be a positive number.
- Default quantity can be 1.
- The quantity should be easy to increase or decrease.

## 5.4 Payment Method

Provide two clearly visible payment options:

- Cash.
- GPay.

The user must select the method used by the customer.

## 5.5 Automatic Amount Calculation

Calculate the purchase amount using:

Amount = Product Price × Quantity

Example:

Product price = ₹50  
Quantity = 3

Amount = ₹50 × 3 = ₹150

## 5.6 Saving a Purchase

When the assistant clicks Add:

1. Validate the entered information.
2. Calculate the purchase amount.
3. Save the purchase to the database immediately.
4. Display the purchase in the dashboard.
5. Update the daily sales summary.
6. Reset the form for the next customer.

The assistant should be able to close the website after saving and return later to continue recording purchases.

## 5.7 Editing and Deleting Purchases

Provide a Delete button for each purchase.

Before deletion, display:

"Are you sure you want to delete this purchase? This action cannot be undone."

If the user confirms:
- Delete the selected purchase.
- Recalculate total sales.
- Recalculate cash sales.
- Recalculate GPay sales.
- Update the dashboard immediately.

The initial version only requires purchase deletion. Editing individual purchases is not necessary unless added later.

Deleting a purchase must never affect unrelated purchase entries.

---

# 6. DAILY SALES CALCULATIONS

All sales calculations must be performed automatically using the saved purchase records.

## 6.1 Total Sales

Total Sales = Sum of all purchase amounts.

Total Sales = Cash Sales + GPay Sales.

## 6.2 Cash Sales

Cash Sales = Sum of amounts from purchases paid through Cash.

## 6.3 GPay Sales

GPay Sales = Sum of amounts from purchases paid through GPay.

## 6.4 Purchase Amount

Purchase Amount = Product Price × Quantity.

## 6.5 Calculation Behaviour

- Recalculate whenever a purchase is added or deleted.
- Do not require manual calculation.
- Use accurate decimal arithmetic for currency.
- Display amounts in Indian Rupees (₹).
- Do not include deleted purchases in the final calculation.

---

# 7. END-OF-DAY SUBMISSION

At the end of the working day, the assistant clicks Submit Day.

This starts the final sales reconciliation process.

The application must not immediately submit the day. It should first display a confirmation warning and then open the cash reconciliation form.

## 7.1 Submission Confirmation

Before opening the final submission form, display:

"Are you sure you want to submit today's sales?

Please check all purchase entries before continuing.

After submission, you will not be able to add, delete, or modify today's purchases."

Provide:
- Cancel.
- Continue.

If Cancel is selected, return to the dashboard without changing anything.

If Continue is selected, open the final reconciliation form.

## 7.2 Cash Reconciliation Form

The form should be divided into three sections.

### SECTION A: OPENING CASH DETAILS

The opening cash is the amount of physical cash already present in the shop before the day's sales begin.

Fields:

1. Opening Cash.
2. Opening Cash Paid (Optional).
3. Opening Balance (Automatic).

The user manually enters the opening cash amount.

The user can select whether cash was given to the owner at the beginning of the day.

If opening cash payment occurred, enter the amount.

If no payment occurred, leave the optional payment disabled.

Calculation:

Opening Balance = Opening Cash − Opening Cash Paid

If no opening payment occurred:

Opening Balance = Opening Cash.

### SECTION B: DAILY SALES DETAILS

These values must be calculated automatically from the purchase records and opening balance.

Fields:

1. Sale.
2. GPay.
3. Cash.
4. Total.

Calculations:

Sale = Total Cash Sales + Total GPay Sales.

GPay = Total GPay Sales.

Cash = Opening Balance + Total Cash Sales.

Total = Opening Balance + Sale.

Equivalent calculation:

Total = Opening Balance + Cash Sales + GPay Sales.

### SECTION C: CLOSING CASH DETAILS

This section records the cash given to the owner at the end of the day.

Fields:

1. Closing Cash Paid (Optional).
2. Closing Balance (Automatic).

The user should be able to select whether closing cash payment occurred.

If payment occurred, enter the amount.

If no payment occurred, the field should remain disabled or empty.

Calculation:

Closing Balance = Cash − Closing Cash Paid.

The Closing Balance represents the remaining physical cash in the shop after the closing payment.

## 7.3 Optional Payment Handling

Opening Cash Paid and Closing Cash Paid must be independent optional fields.

The application must support:

- Payment only at the beginning.
- Payment only at the end.
- Payment at both times.
- No payment at either time.

The user must never be forced to enter a payment amount when no payment occurred.

## 7.4 Validation

- Cash amounts cannot be negative.
- Payment amounts must be valid numeric values.
- Cash paid must not exceed the physical cash available at the relevant stage.
- Automatically calculated balances must not be editable.
- Display all calculations clearly before final submission.

---

# 8. FINAL DAILY BILL / PDF

The primary final output of the application is a daily sales statement in PDF format.

After completing the reconciliation form, the user clicks Generate Bill.

The application generates a clean, printable PDF.

## 8.1 Required Bill Contents

### A. Date

Display the working date.

### B. Opening Details

- Opening Cash.
- Opening Cash Paid, if applicable.
- Opening Balance.

### C. Daily Sales

- Sale.
- Total.
- GPay.
- Cash.

### D. Closing Details

- Closing Cash Paid, if applicable.
- Closing Balance.

## 8.2 Example Bill

DAILY SALES REPORT

Date: DD-MM-YYYY

OPENING DETAILS

Opening Cash: ₹5,000  
Opening Cash Paid: ₹1,000  
Opening Balance: ₹4,000

DAILY SALES

Sale: ₹8,000  
Total: ₹12,000  
GPay: ₹3,000  
Cash: ₹9,000

CLOSING DETAILS

Closing Cash Paid: ₹2,000  
Closing Balance: ₹7,000

End of Report.

The figures above are illustrative.

## 8.3 PDF Requirements

- Generate a proper PDF document.
- Use A4 page dimensions.
- Use readable typography.
- Use clean alignment and spacing.
- Display currency using Indian Rupee formatting.
- Display the date clearly.
- Hide optional payment rows when no payment occurred.
- Do not include unnecessary information.
- Provide a Download PDF button.
- Provide a Print option.

The PDF must contain the finalized calculated values.

The PDF is the final output expected from the application.

---

# 9. DAILY DATA MANAGEMENT AND AUTOMATIC REFRESH

The application must operate using a daily sales session.

A new sales session corresponds to one calendar day.

The website should not simply clear its data whenever the page refreshes.

All active purchase information must be saved in the database.

## 9.1 Same-Day Behaviour

If the user closes the website and reopens it on the same day:

- Restore the existing purchase list.
- Restore the correct daily date.
- Restore all saved purchase information.
- Restore the correct calculated totals.

## 9.2 New-Day Behaviour

When a new calendar day begins:

If the previous day was successfully submitted:
- Start a new daily sales session.
- Display an empty purchase list.
- Display the new current date.
- Keep the product catalogue unchanged.
- Allow new purchases.

If the previous day was not submitted:
- Do not clear previous purchase information.
- Do not automatically start a fresh working day.
- Display a warning.
- Require the user to complete the previous day's submission first.

## 9.3 Unfinished Previous Day Protection

Display the following warning when the user opens the application with an unfinished previous day:

"Previous Day Not Submitted

Your previous day's sales have not been submitted yet.

Please complete the previous day's sales and generate its bill before starting today's records."

The user must complete the previous day's sales before recording new purchases.

## 9.4 Submitted-Day Locking

Once a day is submitted successfully:

- Lock all purchase records belonging to that day.
- Disable adding new purchases.
- Disable deleting purchases.
- Disable modifications.
- Do not allow another submission.
- Generate the final PDF.
- Prepare the application for the next day's session.

---

# 10. DATA STORAGE AND COST OPTIMIZATION

The application should use minimal storage because there is no financial support for maintaining an expensive service.

There is no requirement for a long-term sales history database.

## 10.1 Permanent Data

Keep only essential permanent information:

- Product catalogue.
- Login credentials.

## 10.2 Temporary Data

Store:

- Current working date.
- Purchase records.
- Quantities.
- Payment methods.
- Calculated amounts.
- Opening cash information.
- Closing cash information.
- Submission status.

## 10.3 Daily Cleanup

After successful PDF generation and delivery:

- Preserve the downloaded PDF on the user's device.
- Clear temporary purchase records from the online database.
- Clear completed daily reconciliation data.
- Mark the day as completed or otherwise maintain enough minimal state to prevent duplicate submissions.
- Prepare a fresh session for the next day.

The cleanup must never happen before the final PDF has been generated successfully.

If PDF generation fails, preserve the daily data and allow the user to retry.

## 10.4 Storage Philosophy

Avoid storing:
- Unnecessary historical purchase records.
- Unnecessary transaction analytics.
- Multiple copies of the same report.
- Unnecessary images or media.
- Unnecessary user information.

The product catalogue and login information should remain available across days.

The application should minimize storage usage without sacrificing data reliability.

---

# 11. USER INTERFACE AND DESIGN REQUIREMENTS

The primary user has limited experience with digital applications.

Therefore, usability is more important than visual complexity.

## 11.1 General Design

- Clean and minimal interface.
- Light background.
- High readability.
- Large buttons.
- Large text.
- Clear labels.
- Simple navigation.
- Minimal number of pages.
- Responsive layout.

## 11.2 Interaction Design

- Use clear labels rather than technical terminology.
- Make frequently used actions easy to reach.
- Use obvious Cash and GPay selections.
- Use simple forms.
- Minimize typing.
- Show confirmation messages for destructive operations.
- Display clear error messages.
- Display success messages after saving.
- Make automatic calculations visible.

## 11.3 Important Warnings

Confirmation messages are required for:

1. Deleting a product.
2. Deleting a purchase.
3. Submitting the daily sales.
4. Any action that could permanently discard unsaved information.

The warning messages must explain what will happen before the user confirms.

---

# 12. WEBSITE NAVIGATION

The application should have a small and simple navigation structure.

## Main Pages

### 1. Login
Username and password authentication.

### 2. Dashboard
Current date, purchase list, daily summary, and main actions.

### 3. Manage Products
Add and delete products.

### 4. Add Purchase
Select a product, enter quantity, choose payment method, and save.

### 5. End-of-Day Submission
Opening cash, optional opening payment, automatic calculations, optional closing payment, and final balance.

### 6. PDF Report
Display the generated report with download and print options.

Avoid unnecessary pages such as:
- Customer management.
- Supplier management.
- Inventory tracking.
- Employee management.
- Advanced analytics.
- Profit calculations.
- Financial forecasting.
- Multiple user management.

These are outside the initial project scope.

---

# 13. DATABASE REQUIREMENTS

Recommended database: SQLite for a small initial deployment, or a suitable free managed relational database if required by the selected hosting provider.

Suggested database entities:

## 13.1 Products Table

Fields:
- id
- name
- price
- created_at

The table contains the registered product catalogue.

## 13.2 Daily Sessions Table

Fields:
- id
- business_date
- status
- opening_cash
- opening_cash_paid
- closing_cash_paid
- submitted_at

The status can be:
- OPEN
- SUBMITTED

Only one active unfinished daily session should exist.

## 13.3 Purchases Table

Fields:
- id
- daily_session_id
- product_id (nullable if the product is later deleted)
- product_name_snapshot
- unit_price_snapshot
- quantity
- payment_method
- total_amount
- created_at

Purchase information must be preserved independently of later product catalogue changes.

## 13.4 Data Integrity

- Use database transactions for important operations.
- Prevent duplicate daily submissions.
- Store currency accurately using integer minor units (paise) or an appropriate decimal representation.
- Validate data on the backend.
- Protect submitted records from modification.
- Ensure daily records are associated with the correct date and session.

The database should retain only the minimum information necessary after daily completion.

---

# 14. TECHNICAL STACK

Recommended initial technology stack:

## Frontend
- HTML5
- CSS3
- JavaScript

Responsibilities:
- User interface.
- Dashboard.
- Forms.
- Product selection.
- Purchase entry.
- Confirmation windows.
- Displaying calculated values.

## Backend
- Python.
- Flask.

Responsibilities:
- Authentication.
- Product management.
- Purchase management.
- Daily session management.
- Calculation validation.
- Submission processing.
- PDF generation.
- Database communication.

## Database
- SQLite for a simple local prototype.
- A free managed PostgreSQL or other persistent database for cloud deployment, depending on provider availability and limitations.

## PDF Generation
- A Python PDF generation library such as ReportLab.

## Deployment
- Free-tier cloud hosting where available.
- Persistent database storage.
- HTTPS.
- Custom domain is optional, not necessary for the first version.

The hosting provider must support persistent data storage. Temporary filesystem storage must not be treated as permanent database storage.

---

# 15. SECURITY AND RELIABILITY

Although this is a single-user application, basic security is essential because it is accessible through the internet.

Requirements:

- Secure password hashing.
- HTTPS.
- Secure session cookies.
- Backend authentication checks.
- Protection against unauthorized database operations.
- Input validation.
- Protection against accidental duplicate submissions.
- Server-side calculation validation.
- Proper error handling.
- Database backup or recovery strategy for unfinished daily records.

The application must not trust calculated totals sent from the browser. The backend should calculate and validate all important financial values.

The application should also handle network interruptions without silently losing saved purchases.

---

# 16. IMPORTANT BUSINESS RULES

The following rules must be followed throughout the application:

1. Only one user is supported.
2. The user logs in with a predefined username and password.
3. Product details are managed separately.
4. Products are selected from the existing catalogue.
5. Product prices are automatically retrieved.
6. Purchase amounts are calculated automatically.
7. Every purchase is saved immediately.
8. Purchases are separated by daily sales sessions.
9. The same day's records must remain available after closing and reopening the website.
10. Cash and GPay sales are calculated separately.
11. Opening cash is entered manually.
12. Opening Cash Paid is optional.
13. Closing Cash Paid is optional.
14. Opening and closing payments are independent.
15. All balances are calculated automatically.
16. Purchase deletion requires confirmation.
17. Product deletion requires confirmation.
18. Daily submission requires confirmation.
19. Submitted days cannot be modified.
20. PDF generation must succeed before temporary sales data is cleared.
21. An unfinished previous day must never be automatically discarded.
22. A new day cannot begin recording until the unfinished previous day is completed.
23. Previous sales history does not need to be maintained online.
24. The downloaded PDF is the primary permanent daily sales record.
25. Product information and login credentials remain permanently stored.

---

# 17. ERROR HANDLING

The application should handle common errors clearly.

Examples:

### Login Errors
- Incorrect username or password.
- Expired login session.

### Product Errors
- Empty product name.
- Invalid price.
- Duplicate product.

### Purchase Errors
- No product selected.
- Invalid quantity.
- No payment method selected.
- Network failure during saving.

### Cash Reconciliation Errors
- Negative cash amount.
- Cash paid greater than available cash.
- Missing required opening cash.
- Invalid numeric input.

### Submission Errors
- Attempt to submit an already submitted day.
- Attempt to modify submitted purchases.
- PDF generation failure.
- Network interruption during submission.

Every error should be displayed in simple language that the shop assistant can understand.

---

# 18. COMPLETE APPLICATION WORKFLOW

## Initial Setup

1. Deploy the application.
2. Create the single user account.
3. Add the initial product catalogue.
4. Test the purchase and calculation workflow.

## Daily Working Process

1. Open the website from any device.
2. Log in using username and password.
3. View the current date.
4. Open the dashboard.
5. Click Add Purchase when a customer buys something.
6. Select the product.
7. Enter quantity.
8. Select Cash or GPay.
9. Click Add.
10. Purchase is saved immediately.
11. Continue recording purchases throughout the day.
12. Close the website whenever necessary.
13. Reopen it later to continue from the existing daily records.

## End-of-Day Process

1. Click Submit Day.
2. Read the confirmation warning.
3. Confirm submission.
4. Enter Opening Cash.
5. Select whether Opening Cash Paid occurred.
6. Enter the amount if applicable.
7. Review automatic sales, Cash, GPay, Total, and Opening Balance calculations.
8. Select whether Closing Cash Paid occurred.
9. Enter the amount if applicable.
10. Review Closing Balance.
11. Click Generate Bill.
12. Backend validates the information and finalizes the daily session.
13. Generate the PDF.
14. Provide Download PDF and Print options.
15. Clear temporary daily sales data only after successful PDF delivery.
16. Prepare the next day's empty dashboard.

## Next-Day Process

If the previous day was submitted successfully:
- Start a fresh daily session.

If the previous day was not submitted:
- Preserve its records.
- Display the unfinished-day warning.
- Require completion before allowing a new day's purchases.

---

# 19. PROJECT SCOPE AND FUTURE EXPANSION

## Initial Version (MVP)

The first version must include:

- Login.
- Main dashboard.
- Current date.
- Product management.
- Add purchase.
- Delete purchase.
- Cash/GPay selection.
- Automatic calculations.
- Opening cash details.
- Optional opening payment.
- Optional closing payment.
- End-of-day confirmation.
- Submission locking.
- PDF generation.
- Automatic daily session management.
- Unfinished-day protection.
- Cloud accessibility.

## Not Included in the Initial Version

- Customer accounts.
- Customer billing.
- Stock/inventory tracking.
- Profit and loss reports.
- Multiple users.
- Employee accounts.
- Advanced analytics.
- Historical sales dashboard.
- Online payments.
- Automatic GPay integration.
- Supplier management.

## Possible Future Improvements

These can be considered later without complicating the initial version:

- Better PDF customization.
- Optional backup of daily PDF reports to cloud storage.
- Ability to recover a previously downloaded report if the user loses it.
- Optional product search.
- Better mobile interface.
- Improved offline purchase entry with safe synchronization.

---

# 20. FINAL PROJECT DEFINITION

Daily Sales Manager is a simple, cloud-accessible, single-user daily sales recording application designed for a shop assistant.

It provides an easy way to manage a predefined product catalogue, record customer purchases, track Cash and GPay payments, calculate daily sales and cash balances, and generate a final PDF sales statement.

Its main purpose is not to function as a complete business management or accounting platform. Instead, it replaces the repetitive manual work involved in recording purchases and calculating daily cash balances.

The application prioritizes simplicity, reliability, accurate calculations, low operating costs, and ease of use.

**The final expected output is one accurate, printable daily sales report in PDF format.**