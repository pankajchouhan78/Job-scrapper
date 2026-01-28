"""
ScrapingBee client utility module for web scraping.

This module provides wrapper functions for the ScrapingBee API,
making it easy to scrape websites that block automated access.
"""

import os
from typing import Optional, Dict, Any
from bs4 import BeautifulSoup

try:
    from scrapingbee import ScrapingBeeClient
except ImportError:
    raise ImportError("ScrapingBee is not installed. Run: pip install scrapingbee")


# Default API key - can be overridden via environment variable
SCRAPINGBEE_API_KEY = os.getenv("SCRAPINGBEE_API_KEY", "YOUR_API_KEY_HERE")


def get_client(api_key: Optional[str] = None) -> ScrapingBeeClient:
    """
    Get a ScrapingBee client instance.
    
    Args:
        api_key: Optional API key. If not provided, uses environment variable
                 or default from constants.
    
    Returns:
        ScrapingBeeClient instance
    """
    key = api_key or SCRAPINGBEE_API_KEY
    if key == "YOUR_API_KEY_HERE":
        raise ValueError(
            "ScrapingBee API key not configured. "
            "Set SCRAPINGBEE_API_KEY environment variable or update constants.py"
        )
    return ScrapingBeeClient(api_key=key)


def scrape_url(
    url: str,
    api_key: Optional[str] = None,
    render_js: bool = True,
    premium_proxy: bool = False,
    country_code: Optional[str] = None,
    wait: Optional[int] = None,
    wait_for: Optional[str] = None,
    custom_headers: Optional[Dict[str, str]] = None,
    cookies: Optional[Dict[str, str]] = None,
    return_page_source: bool = False,
    screenshot: bool = False,
    timeout: int = 60000,
) -> Dict[str, Any]:
    """
    Scrape a URL using ScrapingBee API.
    
    Args:
        url: The URL to scrape
        api_key: Optional API key override
        render_js: Whether to render JavaScript (default True)
        premium_proxy: Use premium residential proxies for difficult sites
        country_code: Country code for geo-targeting (e.g., 'us', 'gb')
        wait: Wait time in milliseconds after page load
        wait_for: CSS selector to wait for before returning
        custom_headers: Custom HTTP headers to send
        cookies: Cookies to send with the request
        return_page_source: If True, returns raw HTML instead of parsed soup
        screenshot: If True, returns a screenshot of the page
        timeout: Request timeout in milliseconds
    
    Returns:
        Dict with 'success', 'html'/'soup', 'status_code', 'cost' keys
    """
    client = get_client(api_key)
    
    params = {
        "render_js": render_js,
        "timeout": timeout,
    }
    
    if premium_proxy:
        params["premium_proxy"] = True
    
    if country_code:
        params["country_code"] = country_code
    
    if wait:
        params["wait"] = wait
    
    if wait_for:
        params["wait_for"] = wait_for
    
    if screenshot:
        params["screenshot"] = True
        params["screenshot_full_page"] = True
    
    if custom_headers:
        # ScrapingBee uses Spb-* prefix for forwarded headers
        for key, value in custom_headers.items():
            params[f"forward_headers_pure"] = True
    
    if cookies:
        cookie_str = "; ".join([f"{k}={v}" for k, v in cookies.items()])
        params["cookies"] = cookie_str
    
    try:
        response = client.get(url, params=params)
        
        result = {
            "success": response.status_code == 200,
            "status_code": response.status_code,
            "cost": response.headers.get("Spb-cost", "unknown"),
            "resolved_url": response.headers.get("Spb-resolved-url", url),
        }
        
        if screenshot:
            result["screenshot"] = response.content
        elif return_page_source:
            result["html"] = response.text
        else:
            result["html"] = response.text
            result["soup"] = BeautifulSoup(response.text, "html5lib")
        
        return result
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "status_code": None,
            "cost": 0,
        }


def scrape_with_js_scenario(
    url: str,
    js_scenario: Dict[str, Any],
    api_key: Optional[str] = None,
    premium_proxy: bool = False,
) -> Dict[str, Any]:
    """
    Scrape a URL with JavaScript scenario instructions.
    
    Useful for interacting with pages (clicking, typing, scrolling).
    
    Args:
        url: The URL to scrape
        js_scenario: Dict with 'instructions' list containing actions
        api_key: Optional API key override
        premium_proxy: Use premium proxies
    
    Example js_scenario:
        {
            "instructions": [
                {"wait": 2000},
                {"click": "#search-button"},
                {"wait_for": ".results"},
                {"scroll_y": 500}
            ]
        }
    
    Returns:
        Dict with scraping results
    """
    import json
    
    client = get_client(api_key)
    
    params = {
        "render_js": True,
        "js_scenario": json.dumps(js_scenario),
    }
    
    if premium_proxy:
        params["premium_proxy"] = True
    
    try:
        response = client.get(url, params=params)
        
        return {
            "success": response.status_code == 200,
            "html": response.text,
            "soup": BeautifulSoup(response.text, "html5lib"),
            "status_code": response.status_code,
            "cost": response.headers.get("Spb-cost", "unknown"),
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "status_code": None,
            "cost": 0,
        }

