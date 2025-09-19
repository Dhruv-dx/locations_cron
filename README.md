# Fit19 Location Scraper Workflow Manager

A comprehensive workflow system for managing Fit19 location data scraping, organization, and vector store management through automated cron jobs.

## Overview

This system automates the complete process of:
1. **Scraping** Fit19 location pages for updated information
2. **Organizing** scraped data into dated folders for structured storage
3. **Cleaning** outdated data from the vector store
4. **Ingesting** new data into the vector store
5. **Logging** all operations with detailed audit trails

## Project Structure

```
fit19_loc_cronjobs/
├── workflow_manager.py      # Main workflow orchestrator
├── scrapper.py             # Location page scraper
├── vector_store_creator.py # Vector store management
├── delete_file.py          # File deletion utilities
├── get_list_of_file_ids.py # File ID extraction utilities
├── logger.py               # Logging configuration
├── requirements.txt        # Python dependencies
├── env_template.txt        # Environment variables template
├── README.md              # This file
├── logs/                  # Generated log files
├── file_id_records/       # CSV files tracking file IDs
└── fit19_location_dd-mm-yy/ # Organized scraped data folders
```

## Features

### 🔄 Automated Workflow
- **Sequential Execution**: Each step runs in order with proper error handling
- **Rollback Protection**: Failed steps don't affect previous successful operations
- **Detailed Logging**: Comprehensive logging at every step

### 📁 Smart File Organization
- **Dated Folders**: Scraped data organized by date (`fit19_location_27-01-25/`)
- **CSV Tracking**: All file IDs tracked in timestamped CSV files
- **Automatic Cleanup**: Old log files cleaned up automatically

### 🗄️ Vector Store Management
- **Intelligent Deletion**: Removes last week's data based on CSV records
- **Batch Upload**: Efficiently uploads new data to vector store
- **Rate Limiting**: Built-in delays to respect API limits

### 📊 Comprehensive Logging
- **Console Output**: Real-time progress updates
- **File Logging**: Detailed logs saved to `logs/` directory
- **Error Tracking**: Full error context and stack traces

## Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd fit19_loc_cronjobs
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Set Up Environment Variables
```bash
# Copy the template
cp env_template.txt .env

# Edit .env with your actual values
nano .env
```

Required environment variables:
- `OPENAI_API_KEY`: Your OpenAI API key
- `VECTOR_STORE_ID`: Your vector store ID

### 4. Install Chrome Driver (for Selenium)
The scraper uses Chrome in headless mode. Ensure Chrome is installed and the ChromeDriver is in your PATH.

## Usage

### Running the Complete Workflow

```bash
python workflow_manager.py
```

This will execute all steps in sequence:
1. **Scrape** all Fit19 location pages
2. **Organize** files into dated folder
3. **Delete** last week's data from vector store
4. **Upload** new data to vector store
5. **Log** all operations

### Individual Scripts

You can also run individual components:

```bash
# Run scraper only
python scrapper.py

# Create vector store from specific directory
python vector_store_creator.py

# Delete specific files from vector store
python delete_file.py

# Extract file IDs from CSV
python get_list_of_file_ids.py
```

## Workflow Steps Explained

### Step 1: Scraping (`scrapper.py`)
- Scrapes all configured Fit19 location URLs
- Extracts gym information, membership plans, manager details
- Saves data as markdown files in `location_data_cleaned/`

### Step 2: Organization
- Moves scraped files to dated folder (`fit19_location_27-01-25/`)
- Ensures clean separation between runs
- Maintains historical data structure

### Step 3: Cleanup
- Identifies last week's CSV file
- Extracts file IDs from CSV
- Deletes corresponding files from vector store
- Prevents data accumulation

### Step 4: Ingestion
- Uploads new markdown files to OpenAI
- Adds files to vector store
- Creates new CSV record with file IDs
- Tracks upload timestamps

### Step 5: Logging & Cleanup
- Logs workflow completion
- Cleans up old log files (>30 days)
- Provides summary of operations

## Configuration

### Environment Variables

Create a `.env` file with:

```env
# Required
OPENAI_API_KEY=sk-your-api-key-here
VECTOR_STORE_ID=vs-your-vector-store-id

# Optional
LOG_LEVEL=INFO
```

### Scraper Configuration

Edit `scrapper.py` to modify:
- **URLs to scrape**: Update `URLS_TO_SCRAPE` list
- **Scraping behavior**: Modify wait times and retry logic
- **Output format**: Customize markdown structure

### Workflow Configuration

In `workflow_manager.py`, you can modify:
- **Folder naming**: Change date format in `folder_name`
- **Retention policy**: Adjust log cleanup period
- **Rate limiting**: Modify delays between API calls

## Cron Job Setup

### Linux/macOS
```bash
# Edit crontab
crontab -e

# Add daily execution at 2 AM
0 2 * * * cd /path/to/fit19_loc_cronjobs && python workflow_manager.py >> /var/log/fit19_workflow.log 2>&1
```

### Windows (Task Scheduler)
1. Open Task Scheduler
2. Create Basic Task
3. Set trigger to daily at 2:00 AM
4. Action: Start a program
5. Program: `python`
6. Arguments: `workflow_manager.py`
7. Start in: `C:\path\to\fit19_loc_cronjobs`

## Monitoring

### Log Files
- **Location**: `logs/workflow_manager_YYYY-MM-DD_HH-MM-SS.log`
- **Content**: Detailed step-by-step execution logs
- **Retention**: 30 days (automatic cleanup)

### CSV Records
- **Location**: `file_id_records/file_ids_YYYY-MM-DD_HH-MM-SS.csv`
- **Content**: File ID mappings for vector store tracking
- **Format**: `OriginalFileName, FileID, VectorStoreID, UploadDate`

### Success Indicators
- ✅ Console shows "Workflow completed successfully!"
- ✅ Exit code 0
- ✅ New dated folder created with markdown files
- ✅ New CSV file in `file_id_records/`

## Troubleshooting

### Common Issues

#### 1. Scraper Fails
- **Check**: Chrome/ChromeDriver installation
- **Solution**: Install Chrome and ensure ChromeDriver is in PATH

#### 2. API Key Issues
- **Check**: `.env` file exists and contains valid API key
- **Solution**: Verify API key in OpenAI dashboard

#### 3. Vector Store Access
- **Check**: Vector store ID is correct and accessible
- **Solution**: Verify vector store ID in OpenAI dashboard

#### 4. File Permission Issues
- **Check**: Write permissions for logs and data directories
- **Solution**: Ensure proper file permissions

### Debug Mode

Enable detailed logging by modifying `logger.py`:

```python
# Change log level to DEBUG
logger = setup_logger("workflow_manager", log_level=logging.DEBUG)
```

### Manual Testing

Test individual components:

```bash
# Test scraper
python scrapper.py

# Test vector store operations
python vector_store_creator.py

# Test file deletion
python delete_file.py
```

## Security Considerations

- **API Keys**: Never commit `.env` files to version control
- **File Permissions**: Restrict access to log and data directories
- **Network Security**: Ensure secure access to OpenAI APIs
- **Data Privacy**: Handle scraped data according to privacy policies

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review log files for error details
3. Create an issue with detailed error information

---

**Note**: This workflow is designed for Fit19 location data management. Modify the scraper configuration for other websites or data sources. 