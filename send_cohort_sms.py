#!/usr/bin/env python3
"""
Bolt Food Cohort-Based SMS Sender
High-performance async SMS sending from cohort-generated output.csv
"""

import asyncio
import aiohttp
import pandas as pd
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict
from urllib.parse import quote
import json
import sys


class CohortSMSSender:
    """High-performance SMS sender optimized for speed with comprehensive logging."""
    
    def __init__(
        self,
        username: str,
        password: str,
        base_url: str,
        max_concurrent: int = 500,
        timeout: int = 20
    ):
        """
        Initialize SMS sender with aggressive concurrency settings.
        
        Args:
            username: API username
            password: API password
            base_url: Base API URL
            max_concurrent: Max concurrent requests (default: 500 for speed)
            timeout: Request timeout in seconds (default: 20)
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
        self.campaign_start_time = None
        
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
        self.logger.info("SMS Campaign Started - High Performance Mode")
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
            number: Phone number (already cleaned)
            message: Message text
            distinct_id: Optional distinct ID for logging
            cohort: Optional cohort for logging
            
        Returns:
            Dict with status, number, response, timestamp
        """
        async with self.semaphore:
            try:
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
                    
                    # Log progress every 100 messages in test mode or 500 in full mode
                    progress_interval = 100 if self.max_concurrent <= 100 else 500
                    if self.total_processed % progress_interval == 0:
                        elapsed = (datetime.now() - self.campaign_start_time).total_seconds() if self.campaign_start_time else 1
                        rate = self.total_processed / elapsed
                        self.logger.info(
                            f"Progress: {self.total_processed} processed | "
                            f"{self.total_sent} sent | {self.total_failed} failed | "
                            f"~{rate:.1f} SMS/sec"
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
    
    async def send_bulk_from_dataframe(self, df: pd.DataFrame) -> List[Dict]:
        """
        Send SMS to all numbers from DataFrame with cohort data.
        
        Args:
            df: DataFrame with columns: Distinct ID, Cohort, Phone, message
            
        Returns:
            List of result dictionaries
        """
        self.logger.info(f"Starting bulk send to {len(df)} numbers")
        self.logger.info(f"Cohorts in dataset: {df['Cohort'].unique()[:10]}")
        
        # Create aiohttp session with aggressive settings for maximum speed
        connector = aiohttp.TCPConnector(
            limit=self.max_concurrent, 
            limit_per_host=self.max_concurrent,
            ttl_dns_cache=300,  # Cache DNS for 5 minutes
            force_close=False,  # Keep connections alive
            enable_cleanup_closed=True
        )
        timeout = aiohttp.ClientTimeout(
            total=self.timeout,
            connect=5,  # Quick connection timeout
            sock_read=self.timeout
        )
        
        async with aiohttp.ClientSession(
            connector=connector, 
            timeout=timeout,
            headers={'Accept-Charset': 'UTF-8'}
        ) as session:
            # Create tasks for all numbers
            tasks = []
            for _, row in df.iterrows():
                task = self.send_sms(
                    session, 
                    str(row['Phone']), 
                    str(row['message']),
                    str(row['Distinct ID']),
                    str(row['Cohort'])
                )
                tasks.append(task)
            
            # Execute all tasks concurrently
            self.logger.info(f"Launching {len(tasks)} concurrent requests...")
            self.campaign_start_time = datetime.now()
            results = await asyncio.gather(*tasks, return_exceptions=True)
            end_time = datetime.now()
            
            # Calculate statistics
            total_duration = (end_time - self.campaign_start_time).total_seconds()
            rate = len(df) / total_duration if total_duration > 0 else 0
            
            self.logger.info("=" * 80)
            self.logger.info("Campaign Complete!")
            self.logger.info("=" * 80)
            self.logger.info(f"Total numbers: {len(df)}")
            self.logger.info(f"Successfully sent: {self.total_sent}")
            self.logger.info(f"Failed: {self.total_failed}")
            self.logger.info(f"Total duration: {total_duration:.2f} seconds")
            self.logger.info(f"Average rate: {rate:.2f} SMS/second")
            self.logger.info(f"Success rate: {(self.total_sent/len(df)*100):.2f}%")
            
            # Cohort breakdown
            self.logger.info("\nCohort Breakdown:")
            cohort_stats = df.groupby('Cohort').size()
            for cohort, count in cohort_stats.items():
                self.logger.info(f"  {cohort}: {count} messages")
            
            # Save detailed results to JSON
            summary = {
                "campaign_info": {
                    "start_time": self.campaign_start_time.isoformat(),
                    "end_time": end_time.isoformat(),
                    "duration_seconds": total_duration,
                    "total_numbers": len(df),
                    "successfully_sent": self.total_sent,
                    "failed": self.total_failed,
                    "rate_per_second": rate,
                    "success_rate_percent": (self.total_sent/len(df)*100) if len(df) > 0 else 0,
                    "max_concurrent": self.max_concurrent,
                    "timeout": self.timeout
                },
                "cohort_stats": cohort_stats.to_dict(),
                "results": [r for r in results if not isinstance(r, Exception)]
            }
            
            with open(self.results_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"\nDetailed results saved to: {self.results_file}")
            
            return results


async def main():
    """Main execution function."""
    # Configuration
    USERNAME = "dw8eJS6k6zS06If"
    PASSWORD = "f7CuG21o8_Ej88tD5sY6"
    BASE_URL = "http://212.72.155.180:2375/api/sendmsg.php"
    INPUT_CSV = "output.csv"
    
    # Check for test mode
    TEST_MODE = '--test' in sys.argv or '-t' in sys.argv
    TEST_SIZE = 20
    
    # Performance settings - optimized for speed
    MAX_CONCURRENT = 20 if TEST_MODE else 500
    TIMEOUT = 20
    
    mode_label = "TEST MODE - 20 RANDOM SAMPLES" if TEST_MODE else "HIGH PERFORMANCE MODE"
    print("="*80)
    print(f"BOLT FOOD COHORT-BASED SMS CAMPAIGN - {mode_label}")
    print("="*80)
    print()
    
    # Load data from output.csv
    print(f"Loading data from {INPUT_CSV}...")
    try:
        df = pd.read_csv(INPUT_CSV, encoding='utf-8')
        print(f"✓ Loaded {len(df)} rows")
        print(f"  Columns: {list(df.columns)}")
        
        # Validate required columns
        required_cols = ['Distinct ID', 'Cohort', 'Phone', 'message']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            print(f"Error: Missing required columns: {missing_cols}")
            return
        
        # Test mode: sample 20 random rows
        if TEST_MODE:
            print(f"\n{'='*80}")
            print(f"TEST MODE: Randomly sampling {TEST_SIZE} rows")
            print(f"{'='*80}")
            df = df.sample(n=min(TEST_SIZE, len(df)), random_state=42).reset_index(drop=True)
            print(f"✓ Selected {len(df)} random rows for testing")
        
        # Show cohort distribution
        print("\nCohort Distribution:")
        cohort_counts = df['Cohort'].value_counts()
        for cohort, count in cohort_counts.head(10).items():
            print(f"  {cohort}: {count} messages")
        if len(cohort_counts) > 10:
            print(f"  ... and {len(cohort_counts) - 10} more cohorts")
        
        # Show sample messages in test mode
        if TEST_MODE:
            print("\n" + "="*80)
            print("PREVIEW OF MESSAGES TO BE SENT:")
            print("="*80)
            for idx, row in df.iterrows():
                print(f"\n[{idx+1}] Distinct ID: {row['Distinct ID']}")
                print(f"    Cohort: {row['Cohort']}")
                print(f"    Phone: {row['Phone']}")
                print(f"    Message:")
                print("-" * 80)
                print(row['message'])
                print("-" * 80)
                if idx >= 4:  # Show first 5 full messages
                    remaining = len(df) - 5
                    if remaining > 0:
                        print(f"\n... and {remaining} more messages")
                    break
        else:
            # Show sample message
            print("\nSample Message (first row):")
            print("-" * 80)
            print(df['message'].iloc[0][:200] + "...")
            print("-" * 80)
        
    except FileNotFoundError:
        print(f"Error: {INPUT_CSV} not found!")
        print("Please run cohort_sms_sender.py first to generate output.csv")
        return
    except Exception as e:
        print(f"Error loading CSV: {e}")
        return
    
    # Initialize sender with optimized settings
    sender = CohortSMSSender(
        username=USERNAME,
        password=PASSWORD,
        base_url=BASE_URL,
        max_concurrent=MAX_CONCURRENT,
        timeout=TIMEOUT
    )
    
    # Confirm before sending
    print("\n" + "="*80)
    mode_title = "TEST CAMPAIGN" if TEST_MODE else "OPTIMIZED FOR MAXIMUM SPEED"
    print(f"READY TO SEND SMS CAMPAIGN - {mode_title}")
    print("="*80)
    print(f"Total messages: {len(df)}")
    print(f"Max concurrent: {MAX_CONCURRENT}")
    print(f"Request timeout: {TIMEOUT}s")
    if not TEST_MODE:
        print(f"Estimated time: ~{len(df)/MAX_CONCURRENT:.1f} seconds at max concurrency")
        print(f"Expected rate: ~{MAX_CONCURRENT} SMS/sec")
    else:
        print(f"Estimated time: ~{len(df):.1f} seconds")
    print("="*80)
    
    response = input("\nProceed with sending? (yes/no): ")
    if response.lower() != 'yes':
        print("Campaign cancelled.")
        return
    
    # Send messages
    campaign_label = "test campaign" if TEST_MODE else "high-speed campaign"
    print(f"\nStarting {campaign_label}...\n")
    results = await sender.send_bulk_from_dataframe(df)
    
    print("\n✓ Campaign completed successfully!")
    print(f"  Check logs directory for detailed results")
    
    if TEST_MODE:
        print("\n" + "="*80)
        print("To run the full campaign, execute without --test flag:")
        print("  python send_cohort_sms.py")
        print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
