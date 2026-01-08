#!/usr/bin/env python3
"""
Bolt Food SMS Campaign Sender
Fast, async SMS sending with comprehensive logging and progress tracking.
"""

import asyncio
import aiohttp
import csv
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict
from urllib.parse import quote
import json


class SMSSender:
    """High-performance SMS sender with async requests and detailed logging."""
    
    def __init__(
        self,
        username: str,
        password: str,
        base_url: str,
        max_concurrent: int = 100,
        timeout: int = 30
    ):
        """
        Initialize SMS sender.
        
        Args:
            username: API username
            password: API password
            base_url: Base API URL
            max_concurrent: Max concurrent requests (default: 100)
            timeout: Request timeout in seconds (default: 30)
        """
        self.username = username
        self.password = password
        self.base_url = base_url
        self.max_concurrent = max_concurrent
        self.timeout = timeout
        self.semaphore = asyncio.Semaphore(max_concurrent)
        
        # Statistics
        self.total_sent = 0
        self.total_failed = 0
        self.total_processed = 0
        
        # Setup logging
        self.setup_logging()
    
    def setup_logging(self):
        """Setup comprehensive logging with file and console handlers."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # Main log file
        self.log_file = log_dir / f"sms_campaign_{timestamp}.log"
        
        # Success log file
        self.success_log = log_dir / f"success_{timestamp}.log"
        
        # Failed log file
        self.failed_log = log_dir / f"failed_{timestamp}.log"
        
        # JSON results file for detailed analysis
        self.results_file = log_dir / f"results_{timestamp}.json"
        
        # Configure main logger with UTF-8 encoding
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_file, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Setup separate loggers for success and failures with UTF-8 encoding
        self.success_logger = logging.getLogger('success')
        self.success_logger.setLevel(logging.INFO)
        success_handler = logging.FileHandler(self.success_log, encoding='utf-8')
        success_handler.setFormatter(logging.Formatter('%(message)s'))
        self.success_logger.addHandler(success_handler)
        self.success_logger.propagate = False
        
        self.failed_logger = logging.getLogger('failed')
        self.failed_logger.setLevel(logging.INFO)
        failed_handler = logging.FileHandler(self.failed_log, encoding='utf-8')
        failed_handler.setFormatter(logging.Formatter('%(message)s'))
        self.failed_logger.addHandler(failed_handler)
        self.failed_logger.propagate = False
        
        self.logger.info("=" * 80)
        self.logger.info("SMS Campaign Started")
        self.logger.info("=" * 80)
        self.logger.info(f"Log file: {self.log_file}")
        self.logger.info(f"Success log: {self.success_log}")
        self.logger.info(f"Failed log: {self.failed_log}")
        self.logger.info(f"Results file: {self.results_file}")
        self.logger.info(f"Max concurrent requests: {self.max_concurrent}")
        self.logger.info(f"Request timeout: {self.timeout}s")
    
    async def send_sms(
        self,
        session: aiohttp.ClientSession,
        number: str,
        message: str,
        distinct_id: str = None,
        cohort: str = None
    ) -> Dict:
        """
        Send SMS to a single number.
        
        Args:
            session: aiohttp session
            number: Phone number
            message: Message text
            distinct_id: Optional distinct ID for logging
            cohort: Optional cohort for logging
            
        Returns:
            Dict with status, number, response, timestamp
        """
        async with self.semaphore:
            try:
                # Clean the number (remove any whitespace)
                number = number.strip()
                
                # URL encode the message
                encoded_message = quote(message)
                
                # Build URL with UTF-8 support for Georgian text
                url = (
                    f"{self.base_url}?"
                    f"username={self.username}&"
                    f"password={self.password}&"
                    f"num={number}&"
                    f"msg={encoded_message}&"
                    f"utf=1"
                )
                
                # Send request
                start_time = datetime.now()
                async with session.get(url, timeout=self.timeout) as response:
                    response_text = await response.text(encoding='utf-8')
                    end_time = datetime.now()
                    duration = (end_time - start_time).total_seconds()
                    
                    result = {
                        "distinct_id": distinct_id,
                        "cohort": cohort,
                        "number": number,
                        "status": "success" if response.status == 200 else "failed",
                        "http_status": response.status,
                        "response": response_text.strip(),
                        "timestamp": start_time.isoformat(),
                        "duration_seconds": duration
                    }
                    
                    # Log based on status
                    if response.status == 200:
                        self.total_sent += 1
                        log_msg = f"{number}|{response_text.strip()}|{start_time.isoformat()}|{duration:.2f}s"
                        if distinct_id:
                            log_msg = f"{distinct_id}|{cohort}|{log_msg}"
                        self.success_logger.info(log_msg)
                    else:
                        self.total_failed += 1
                        log_msg = f"{number}|HTTP {response.status}|{response_text.strip()}|{start_time.isoformat()}"
                        if distinct_id:
                            log_msg = f"{distinct_id}|{cohort}|{log_msg}"
                        self.failed_logger.info(log_msg)
                    
                    self.total_processed += 1
                    
                    # Log progress every 100 messages
                    if self.total_processed % 100 == 0:
                        self.logger.info(
                            f"Progress: {self.total_processed} processed | "
                            f"{self.total_sent} sent | {self.total_failed} failed"
                        )
                    
                    return result
                    
            except asyncio.TimeoutError:
                self.total_failed += 1
                self.total_processed += 1
                result = {
                    "distinct_id": distinct_id,
                    "cohort": cohort,
                    "number": number,
                    "status": "timeout",
                    "error": "Request timeout",
                    "timestamp": datetime.now().isoformat()
                }
                log_msg = f"{number}|TIMEOUT|Request timeout"
                if distinct_id:
                    log_msg = f"{distinct_id}|{cohort}|{log_msg}"
                self.failed_logger.info(log_msg)
                return result
                
            except Exception as e:
                self.total_failed += 1
                self.total_processed += 1
                result = {
                    "distinct_id": distinct_id,
                    "cohort": cohort,
                    "number": number,
                    "status": "error",
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }
                log_msg = f"{number}|ERROR|{str(e)}"
                if distinct_id:
                    log_msg = f"{distinct_id}|{cohort}|{log_msg}"
                self.failed_logger.info(log_msg)
                self.logger.error(f"Error sending to {number}: {e}")
                return result
    
    async def send_bulk(self, data: List[Dict]) -> List[Dict]:
        """
        Send SMS to multiple numbers with personalized messages.
        
        Args:
            data: List of dicts with keys: phone, message, distinct_id, cohort
            
        Returns:
            List of result dictionaries
        """
        self.logger.info(f"Starting bulk send to {len(data)} numbers")
        
        # Create aiohttp session with connection pooling and UTF-8 encoding
        connector = aiohttp.TCPConnector(limit=self.max_concurrent, limit_per_host=self.max_concurrent)
        timeout = aiohttp.ClientTimeout(total=self.timeout)
        
        async with aiohttp.ClientSession(
            connector=connector, 
            timeout=timeout,
            headers={'Accept-Charset': 'UTF-8'}
        ) as session:
            # Create tasks for all numbers
            tasks = [
                self.send_sms(
                    session, 
                    item['phone'], 
                    item['message'],
                    item.get('distinct_id'),
                    item.get('cohort')
                )
                for item in data
            ]
            
            # Execute all tasks concurrently
            start_time = datetime.now()
            results = await asyncio.gather(*tasks, return_exceptions=True)
            end_time = datetime.now()
            
            # Calculate statistics
            total_duration = (end_time - start_time).total_seconds()
            rate = len(data) / total_duration if total_duration > 0 else 0
            
            self.logger.info("=" * 80)
            self.logger.info("Campaign Complete!")
            self.logger.info("=" * 80)
            self.logger.info(f"Total numbers: {len(data)}")
            self.logger.info(f"Successfully sent: {self.total_sent}")
            self.logger.info(f"Failed: {self.total_failed}")
            self.logger.info(f"Total duration: {total_duration:.2f} seconds")
            self.logger.info(f"Average rate: {rate:.2f} SMS/second")
            self.logger.info(f"Success rate: {(self.total_sent/len(data)*100):.2f}%")
            
            # Save detailed results to JSON
            summary = {
                "campaign_info": {
                    "start_time": start_time.isoformat(),
                    "end_time": end_time.isoformat(),
                    "duration_seconds": total_duration,
                    "total_numbers": len(data),
                    "successfully_sent": self.total_sent,
                    "failed": self.total_failed,
                    "rate_per_second": rate,
                    "success_rate_percent": (self.total_sent/len(data)*100) if data else 0
                },
                "results": [r for r in results if not isinstance(r, Exception)]
            }
            
            with open(self.results_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Detailed results saved to: {self.results_file}")
            
            return results
    
    @staticmethod
    def load_data_from_csv(csv_file: str) -> List[Dict]:
        """
        Load phone numbers and messages from CSV file.
        
        Args:
            csv_file: Path to CSV file (output.csv with Distinct ID, Cohort, Phone, message)
            
        Returns:
            List of dicts with phone, message, distinct_id, cohort
        """
        data = []
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get('Phone') and row.get('message'):
                    data.append({
                        'phone': row['Phone'].strip(),
                        'message': row['message'],
                        'distinct_id': row.get('Distinct ID', ''),
                        'cohort': row.get('Cohort', '')
                    })
        return data


async def main():
    """Main execution function."""
    # Configuration
    USERNAME = "dw8eJS6k6zS06If"
    PASSWORD = "f7CuG21o8_Ej88tD5sY6"
    BASE_URL = "http://212.72.155.180:2375/api/sendmsg.php"
    CSV_FILE = "output.csv"
    
    # Initialize sender
    sender = SMSSender(
        username=USERNAME,
        password=PASSWORD,
        base_url=BASE_URL,
        max_concurrent=100,  # Reliable concurrency level
        timeout=30
    )
    
    # Load data
    print(f"Loading data from {CSV_FILE}...")
    try:
        data = SMSSender.load_data_from_csv(CSV_FILE)
        print(f"Loaded {len(data)} messages")
        
        # Show sample
        if data:
            sample = data[0]
            print(f"\nSample message:")
            print(f"  Distinct ID: {sample['distinct_id']}")
            print(f"  Cohort: {sample['cohort']}")
            print(f"  Phone: {sample['phone']}")
            print(f"  Message preview: {sample['message'][:100]}...")
    except FileNotFoundError:
        print(f"Error: {CSV_FILE} not found!")
        print("Please run cohort_sms_sender.py first to generate output.csv")
        return
    except Exception as e:
        print(f"Error loading data: {e}")
        return
    
    # Confirm before sending
    print("\n" + "="*80)
    print("READY TO SEND SMS CAMPAIGN")
    print("="*80)
    print(f"Total messages: {len(data)}")
    print(f"Concurrency: 100 requests")
    print(f"Estimated time: ~{len(data)/100:.1f} seconds at 100 SMS/sec")
    print("="*80)
    
    response = input("\nProceed with sending? (yes/no): ")
    if response.lower() != 'yes':
        print("Campaign cancelled.")
        return
    
    # Send messages
    print("\nStarting campaign...\n")
    results = await sender.send_bulk(data)
    
    print("\n✓ Campaign completed successfully!")
    print(f"  Check logs directory for detailed results")


if __name__ == "__main__":
    asyncio.run(main())
