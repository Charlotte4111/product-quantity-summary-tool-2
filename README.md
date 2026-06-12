# Product Quantity Summary Tool

This is a simple Streamlit web app for summarizing skincare sample quantities.

## What it does

Upload an Excel file and the app will calculate:

- Product Serial Number
- Product Name
- Required Quantity per product
- Total Required Quantity

You can also download the summary as an Excel file.

## Required Excel columns

Your Excel file should include columns similar to:

- Product Serial Number
- Product Name
- Qty

The app also supports similar names such as:

- SKU
- Product Code
- Item Code
- Item Name
- Quantity
- Required Qty
- Need Qty

## How to run locally

Open Terminal in this folder and run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app will open in your browser.

## How to deploy

1. Create a GitHub repository.
2. Upload these files:
   - app.py
   - requirements.txt
   - README.md
3. Go to Streamlit Community Cloud.
4. Connect your GitHub account.
5. Select your repository.
6. Set the main file path as:
   - app.py
7. Click Deploy.
8. Share the generated app link with your team.
