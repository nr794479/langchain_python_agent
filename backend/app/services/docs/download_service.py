"""
Document Download Service
Handles downloading PDF files from URLs or file paths
"""

import os
import requests
import tempfile
import shutil
import logging
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

logger = logging.getLogger("app.download_service")


class DownloadService:
    """Service for downloading and managing document files"""
    
    def __init__(self, download_dir: Optional[str] = None):
        """
        Initialize download service
        
        Args:
            download_dir: Directory to store downloaded files (defaults to temp)
        """
        self.download_dir = download_dir or tempfile.gettempdir()
        Path(self.download_dir).mkdir(parents=True, exist_ok=True)
    
    def download_pdf(self, url_or_path: str) -> str:
        """
        Download a PDF file from URL or copy from local path
        
        Args:
            url_or_path: URL or local file path to PDF
            
        Returns:
            Path to the downloaded/copied PDF file
            
        Raises:
            Exception: If download or copy fails
        """
        # Check if it's a local file path
        if os.path.isfile(url_or_path):
            return self._copy_local_file(url_or_path)
        
        # Otherwise treat as URL
        return self._download_from_url(url_or_path)
    
    def _copy_local_file(self, file_path: str) -> str:
        """
        Copy a local PDF file to temp directory
        
        Args:
            file_path: Path to local PDF file
            
        Returns:
            Path to copied file
        """
        try:
            if not file_path.lower().endswith('.pdf'):
                logger.warning(f"File does not have .pdf extension: {file_path}")
            
            # Create a temp file with .pdf extension
            temp_file = tempfile.NamedTemporaryFile(
                mode='wb',
                suffix='.pdf',
                dir=self.download_dir,
                delete=False
            )
            temp_path = temp_file.name
            temp_file.close()
            
            # Copy the file
            shutil.copy2(file_path, temp_path)
            logger.info(f"Copied local file: {file_path} -> {temp_path}")
            
            return temp_path
            
        except Exception as e:
            logger.error(f"Error copying local file {file_path}: {e}")
            raise Exception(f"Failed to copy local file: {e}")
    
    def _download_from_url(self, url: str) -> str:
        """
        Download a PDF file from a URL
        
        Args:
            url: URL to download from
            
        Returns:
            Path to downloaded file
        """
        try:
            logger.info(f"Downloading from URL: {url}")
            
            # Parse URL to get filename
            parsed_url = urlparse(url)
            filename = os.path.basename(parsed_url.path) or "downloaded.pdf"
            
            # Ensure .pdf extension
            if not filename.lower().endswith('.pdf'):
                filename += '.pdf'
            
            # Create temp file
            temp_file = tempfile.NamedTemporaryFile(
                mode='wb',
                suffix='.pdf',
                dir=self.download_dir,
                delete=False
            )
            temp_path = temp_file.name
            
            # Download with streaming for large files
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            # Check content type
            content_type = response.headers.get('content-type', '').lower()
            if 'pdf' not in content_type and 'octet-stream' not in content_type:
                logger.warning(f"Unexpected content type: {content_type}")
            
            # Write to file in chunks
            chunk_size = 8192
            total_size = 0
            for chunk in response.iter_content(chunk_size=chunk_size):
                if chunk:
                    temp_file.write(chunk)
                    total_size += len(chunk)
            
            temp_file.close()
            
            logger.info(f"Downloaded {total_size} bytes to {temp_path}")
            return temp_path
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error downloading from URL {url}: {e}")
            raise Exception(f"Failed to download from URL: {e}")
        except Exception as e:
            logger.error(f"Unexpected error downloading {url}: {e}")
            raise Exception(f"Failed to download file: {e}")
    
    def cleanup_file(self, file_path: str):
        """
        Delete a downloaded file
        
        Args:
            file_path: Path to file to delete
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug(f"Cleaned up file: {file_path}")
        except Exception as e:
            logger.warning(f"Error cleaning up file {file_path}: {e}")
