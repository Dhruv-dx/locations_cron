#!/usr/bin/env python3
"""
Chuze Fitness Location Scraper Workflow Manager

This script orchestrates the complete workflow for managing daily scraper cron jobs:
1. Run the scraper script to scrape all locations pages
2. Organize scraped files into dated folders
3. Delete outdated files from vector store (from yesterday's run)
4. Ingest new data into vector store
5. Clean up location folders older than 14 days (retention policy)
6. Maintain detailed logs and CSV files

Designed for daily execution - deletes previous day's files and ingests fresh data.

"""

import os
import sys
import shutil
import subprocess
import csv
import glob
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
import logging

from dotenv import load_dotenv
from openai import OpenAI

from logger import setup_logger


class WorkflowManager:
    """Manages the complete Chuze Fitness location scraping and vector store workflow."""
    
    def __init__(self):
        """Initialize the workflow manager with configuration."""
        # Load environment variables
        load_dotenv()
        
        # Setup logging
        self.logger = setup_logger("workflow_manager")
        
        # Configuration
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.vector_store_id = os.getenv("VECTOR_STORE_ID")
        
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        if not self.vector_store_id:
            raise ValueError("VECTOR_STORE_ID not found in environment variables")
        
        # Initialize OpenAI client
        self.client = OpenAI(api_key=self.openai_api_key)
        
        # Get current date for folder naming
        self.current_date = datetime.now().strftime("%d-%m-%y")
        self.folder_name = f"chuze_fitness_location_{self.current_date}"
        
        # Directories
        self.base_dir = Path.cwd()
        self.organized_data_dir = self.base_dir / self.folder_name
        self.logs_dir = self.base_dir / "logs"
        self.csv_dir = self.base_dir / "file_id_records"
        
        # Ensure directories exist
        self._ensure_directories()
        
        self.logger.info("Workflow Manager initialized successfully")
        self.logger.info(f"Current date: {self.current_date}")
        self.logger.info(f"Folder name: {self.folder_name}")
    
    def _ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        directories = [
            self.organized_data_dir,
            self.logs_dir,
            self.csv_dir
        ]
        
        for directory in directories:
            directory.mkdir(exist_ok=True)
            self.logger.debug(f"Ensured directory exists: {directory}")
    
    def step_1_run_scraper(self) -> bool:

        self.logger.info("=" * 50)
        self.logger.info("STEP 1: Running scraper script")
        self.logger.info("=" * 50)
        
        try:
            # Run the scraper script with real-time output
            self.logger.info("Executing scraper.py...")
            
            # Use Popen for real-time output and better error handling
            process = subprocess.Popen(
                [sys.executable, "scrapper.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=self.base_dir,
                bufsize=1,
                universal_newlines=True
            )
            
            # Read output in real-time with timeout
            output_lines = []
            try:
                for line in iter(process.stdout.readline, ''):
                    line = line.rstrip()
                    if line:
                        self.logger.info(f"SCRAPER: {line}")
                        output_lines.append(line)
                
                # Wait for process to complete with timeout (45 minutes max)
                try:
                    process.wait(timeout=2700)  # 45 minutes
                except subprocess.TimeoutExpired:
                    self.logger.error("Scraper process timed out after 45 minutes")
                    process.kill()
                    process.wait()
                    return False
                    
            except Exception as e:
                self.logger.error(f"Error reading scraper output: {str(e)}")
                process.kill()
                process.wait()
                return False
            
            if process.returncode == 0:
                self.logger.info("Scraper executed successfully")
                return True
            else:
                self.logger.error(f"Scraper failed with return code: {process.returncode}")
                # Log the last few lines of output for debugging
                if output_lines:
                    self.logger.error("Last few lines of scraper output:")
                    for line in output_lines[-10:]:  # Last 10 lines
                        self.logger.error(f"  {line}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error running scraper: {str(e)}")
            return False
    
    def step_2_verify_scraped_files(self) -> bool:

        self.logger.info("=" * 50)
        self.logger.info("STEP 2: Verifying scraped files")
        self.logger.info("=" * 50)
        
        try:
            # Check if the dated folder exists (created by scrapper.py)
            if not self.organized_data_dir.exists():
                self.logger.error(f"Scraped data folder not found: {self.organized_data_dir}")
                self.logger.error("The scraper may have failed or no data was scraped")
                return False
            
            # Get all markdown files from the dated folder
            md_files = list(self.organized_data_dir.glob("*.md"))
            
            if not md_files:
                self.logger.error(f"No markdown files found in {self.organized_data_dir}")
                self.logger.error("The scraper may have failed to generate any files")
                return False
            
            self.logger.info(f"Found {len(md_files)} markdown files in {self.folder_name}")
            for md_file in md_files:
                self.logger.debug(f"  - {md_file.name}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error verifying scraped files: {str(e)}")
            return False
    
    def step_3_delete_outdated_files(self) -> bool:

        self.logger.info("=" * 50)
        self.logger.info("STEP 3: Deleting outdated location files from vector store")
        self.logger.info("=" * 50)
        
        try:
            # Find yesterday's CSV file (1 day ago for daily execution)
            yesterday_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
            csv_pattern = f"file_ids_{yesterday_date}_*.csv"
            csv_files = list(self.csv_dir.glob(csv_pattern))
            
            if not csv_files:
                self.logger.warning(f"No CSV files found for yesterday ({yesterday_date})")
                return True  # Not an error, just no files to delete
            
            # Use the most recent CSV file from yesterday
            latest_csv = max(csv_files, key=lambda x: x.stat().st_mtime)
            self.logger.info(f"Using CSV file: {latest_csv}")
            
            # Extract location file IDs from CSV (only gym location files)
            location_file_ids = self._extract_location_file_ids_from_csv(latest_csv)
            
            if not location_file_ids:
                self.logger.warning("No location file IDs found in CSV file")
                return True
            
            self.logger.info(f"Found {len(location_file_ids)} location file IDs to delete")
            
            # Delete files from vector store
            deleted_count = 0
            failed_count = 0
            
            for filename, file_id in location_file_ids:
                try:
                    response = self.client.vector_stores.files.delete(
                        vector_store_id=self.vector_store_id,
                        file_id=file_id
                    )
                    
                    if response.deleted:
                        deleted_count += 1
                        self.logger.info(f"Successfully deleted: {filename} (ID: {file_id})")
                    else:
                        failed_count += 1
                        self.logger.warning(f"Failed to delete: {filename} (ID: {file_id})")
                        
                except Exception as e:
                    failed_count += 1
                    self.logger.error(f"Error deleting {filename} ({file_id}): {str(e)}")
            
            self.logger.info(f"Deletion summary: {deleted_count} deleted, {failed_count} failed")
            return failed_count == 0
            
        except Exception as e:
            self.logger.error(f"Error deleting outdated files: {str(e)}")
            return False
    
    def _extract_file_ids_from_csv(self, csv_file: Path) -> List[str]:

        file_ids = []
        
        try:
            with open(csv_file, 'r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                
                if 'FileID' not in reader.fieldnames:
                    self.logger.error("CSV file does not contain 'FileID' column")
                    return []
                
                for row in reader:
                    file_id = row['FileID'].strip()
                    if file_id:
                        file_ids.append(file_id)
            
            return file_ids
            
        except Exception as e:
            self.logger.error(f"Error reading CSV file: {str(e)}")
            return []
    
    def _extract_location_file_ids_from_csv(self, csv_file: Path) -> List[tuple]:

        location_file_ids = []
        
        try:
            with open(csv_file, 'r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                
                required_columns = ['OriginalFileName', 'FileID']
                missing_columns = [col for col in required_columns if col not in reader.fieldnames]
                if missing_columns:
                    self.logger.error(f"CSV file missing required columns: {missing_columns}")
                    return []
                
                for row in reader:
                    filename = row['OriginalFileName'].strip()
                    file_id = row['FileID'].strip()
                    
                    # Only include gym location files with the specific pattern
                    if filename and file_id:

                        is_old_location_file = (
                            filename.startswith('chuze_fitness_') and 
                            filename.endswith('.md') and
                            not filename.startswith('chuzefitness.com_')  # Exclude general site pages
                        )
                        
                        is_new_location_file = (
                            filename.startswith('location_chuze_fitness_') and filename.endswith('_cleaned.md')
                        )
                        
                        if is_old_location_file or is_new_location_file:
                            location_file_ids.append((filename, file_id))
                            self.logger.debug(f"Found location file: {filename}")
                        else:
                            self.logger.debug(f"Skipping non-location file: {filename}")
            
            return location_file_ids
            
        except Exception as e:
            self.logger.error(f"Error reading CSV file: {str(e)}")
            return []
    
    def step_4_ingest_new_data(self) -> bool:

        self.logger.info("=" * 50)
        self.logger.info("STEP 4: Ingesting new data into vector store")
        self.logger.info("=" * 50)
        
        try:
            # Check if organized data directory has files
            md_files = list(self.organized_data_dir.glob("*.md"))
            
            if not md_files:
                self.logger.error("No markdown files found in organized data directory")
                return False
            
            self.logger.info(f"Found {len(md_files)} markdown files to ingest")
            
            # Create CSV file for this ingestion
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            csv_filename = self.csv_dir / f"file_ids_{timestamp}.csv"
            
            # Upload files and add to vector store
            uploaded_count = 0
            failed_count = 0
            
            with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
                csv_writer = csv.writer(csvfile)
                csv_writer.writerow(["OriginalFileName", "FileID", "VectorStoreID", "UploadDate"])
                
                for md_file in md_files:
                    try:
                        # Upload file to OpenAI
                        with open(md_file, "rb") as file_content:
                            result = self.client.files.create(
                                file=file_content,
                                purpose="assistants"
                            )
                        
                        file_id = result.id
                        self.logger.debug(f"Uploaded {md_file.name} with ID: {file_id}")
                        
                        # Add file to vector store
                        self.client.vector_stores.files.create(
                            vector_store_id=self.vector_store_id,
                            file_id=file_id
                        )
                        
                        # Write to CSV
                        csv_writer.writerow([
                            md_file.name,
                            file_id,
                            self.vector_store_id,
                            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        ])
                        
                        uploaded_count += 1
                        self.logger.debug(f"Added {md_file.name} to vector store")
                        
                        # Small delay to avoid rate limits
                        import time
                        time.sleep(1)
                        
                    except Exception as e:
                        failed_count += 1
                        self.logger.error(f"Error processing {md_file.name}: {str(e)}")
            
            self.logger.info(f"Ingestion summary: {uploaded_count} uploaded, {failed_count} failed")
            self.logger.info(f"File IDs recorded in: {csv_filename}")
            
            return failed_count == 0
            
        except Exception as e:
            self.logger.error(f"Error ingesting new data: {str(e)}")
            return False
    
    def step_5_cleanup_old_folders(self) -> bool:

        self.logger.info("=" * 50)
        self.logger.info("STEP 5: Cleaning up old location folders")
        self.logger.info("=" * 50)
        
        try:
            # Clean up location folders older than 14 days
            success = self._cleanup_old_location_folders(retention_days=14)
            
            if success:
                self.logger.info("Location folder cleanup completed successfully")
            else:
                self.logger.warning("Location folder cleanup completed with some failures")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error during location folder cleanup step: {str(e)}")
            return False
    
    def step_6_final_cleanup_and_logging(self) -> None:
 
        self.logger.info("=" * 50)
        self.logger.info("STEP 6: Final cleanup and logging")
        self.logger.info("=" * 50)
        
        # Log workflow completion
        self.logger.info("Workflow completed successfully!")
        self.logger.info(f"Organized data location: {self.organized_data_dir}")
        self.logger.info(f"Logs location: {self.logs_dir}")
        self.logger.info(f"CSV records location: {self.csv_dir}")
        
        # Optional: Clean up old log files (keep last 7 days)
        self._cleanup_old_logs()
    
    def _cleanup_old_logs(self) -> None:
        """Clean up log files older than 7 days (keeping 1 week for daily operations)."""
        try:
            cutoff_date = datetime.now() - timedelta(days=7)
            log_files = list(self.logs_dir.glob("*.log"))
            
            deleted_count = 0
            for log_file in log_files:
                if datetime.fromtimestamp(log_file.stat().st_mtime) < cutoff_date:
                    log_file.unlink()
                    deleted_count += 1
            
            if deleted_count > 0:
                self.logger.info(f"Cleaned up {deleted_count} old log files (older than 7 days)")
                
        except Exception as e:
            self.logger.warning(f"Error during log cleanup: {str(e)}")
    
    def _get_location_folders_older_than_days(self, days: int) -> List[Path]:

        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            location_folders = []
            
            # Pattern to match chuze_fitness_location_* folders
            pattern = "chuze_fitness_location_*"
            
            for folder_path in self.base_dir.glob(pattern):
                if folder_path.is_dir():
                    # Get folder creation/modification time
                    folder_mtime = datetime.fromtimestamp(folder_path.stat().st_mtime)
                    
                    if folder_mtime < cutoff_date:
                        location_folders.append(folder_path)
                        self.logger.debug(f"Found old folder: {folder_path.name} (modified: {folder_mtime})")
            
            return location_folders
            
        except Exception as e:
            self.logger.error(f"Error finding old location folders: {str(e)}")
            return []
    
    def _cleanup_old_location_folders(self, retention_days: int = 14) -> bool:

        try:
            self.logger.info(f"Starting cleanup of location folders older than {retention_days} days")
            
            # Get folders older than retention period
            old_folders = self._get_location_folders_older_than_days(retention_days)
            
            if not old_folders:
                self.logger.info("No old location folders found for cleanup")
                return True
            
            self.logger.info(f"Found {len(old_folders)} location folders to delete:")
            for folder in old_folders:
                self.logger.info(f"  - {folder.name}")
            
            # Delete old folders
            deleted_count = 0
            failed_count = 0
            
            for folder_path in old_folders:
                try:
                    # Count files in folder for logging
                    file_count = len(list(folder_path.glob("*.md")))
                    
                    # Remove the entire folder and its contents
                    shutil.rmtree(folder_path)
                    
                    deleted_count += 1
                    self.logger.info(f"Successfully deleted folder: {folder_path.name} ({file_count} files)")
                    
                except Exception as e:
                    failed_count += 1
                    self.logger.error(f"Failed to delete folder {folder_path.name}: {str(e)}")
            
            # Log summary
            if deleted_count > 0:
                self.logger.info(f"Folder cleanup summary: {deleted_count} folders deleted, {failed_count} failed")
            
            return failed_count == 0
            
        except Exception as e:
            self.logger.error(f"Error during location folder cleanup: {str(e)}")
            return False
    
    def run_workflow(self) -> bool:

        self.logger.info("Starting Chuze Fitness Location Scraper Workflow")
        self.logger.info(f"Workflow started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        steps = [
            ("Step 1: Run Scraper", self.step_1_run_scraper),
            ("Step 2: Verify Scraped Files", self.step_2_verify_scraped_files),
            ("Step 3: Delete Outdated Files", self.step_3_delete_outdated_files),
            ("Step 4: Ingest New Data", self.step_4_ingest_new_data),
            ("Step 5: Cleanup Old Folders", self.step_5_cleanup_old_folders),
        ]
        
        for step_name, step_function in steps:
            self.logger.info(f"\nExecuting {step_name}...")
            
            try:
                success = step_function()
                if not success:
                    self.logger.error(f"{step_name} failed!")
                    return False
                    
                self.logger.info(f"{step_name} completed successfully")
                
            except Exception as e:
                self.logger.error(f"Unexpected error in {step_name}: {str(e)}")
                return False
        
        # Final cleanup and logging
        self.step_6_final_cleanup_and_logging()
        
        self.logger.info("Workflow completed successfully!")
        return True


def main():
    """Main entry point for the workflow."""
    try:
        workflow = WorkflowManager()
        success = workflow.run_workflow()
        
        if success:
            print("Workflow completed successfully!")
            sys.exit(0)
        else:
            print(" Workflow failed!")
            sys.exit(1)
            
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main() 