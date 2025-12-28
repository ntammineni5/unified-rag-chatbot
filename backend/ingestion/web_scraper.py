"""Web scraping utilities using Firecrawl and Playwright."""

from typing import Protocol
from urllib.parse import urljoin, urlparse

from core.config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)


class WebPage:
    """Represents a scraped web page."""

    def __init__(self, url: str, content: str, title: str = ""):
        self.url = url
        self.content = content
        self.title = title


class WebScraper(Protocol):
    """Protocol for web scrapers."""

    async def scrape(self, url: str, crawl_depth: int = 1) -> list[WebPage]:
        """Scrape URL and return list of pages."""
        ...


class FirecrawlScraper:
    """Web scraper using Firecrawl API."""

    def __init__(self, api_key: str) -> None:
        """Initialize Firecrawl scraper."""
        try:
            from firecrawl import FirecrawlApp

            self.app = FirecrawlApp(api_key=api_key)
            logger.info("Initialized Firecrawl scraper")
        except ImportError:
            logger.error("Firecrawl package not installed")
            raise

    async def scrape(self, url: str, crawl_depth: int = 1) -> list[WebPage]:
        """Scrape URL using Firecrawl."""
        try:
            logger.info("Scraping URL with Firecrawl", url=url, depth=crawl_depth)

            if crawl_depth > 1:
                # Use crawl for multiple pages
                result = self.app.crawl_url(
                    url,
                    params={
                        "crawlerOptions": {"maxDepth": crawl_depth, "limit": 10},
                        "pageOptions": {"onlyMainContent": True},
                    },
                )
                pages = result.get("data", [])
            else:
                # Use scrape for single page
                result = self.app.scrape_url(
                    url, params={"formats": ["markdown"], "onlyMainContent": True}
                )
                pages = [result]

            web_pages = []
            for page in pages:
                web_page = WebPage(
                    url=page.get("metadata", {}).get("sourceURL", url),
                    content=page.get("markdown", page.get("content", "")),
                    title=page.get("metadata", {}).get("title", ""),
                )
                web_pages.append(web_page)

            logger.info(
                "Successfully scraped URL",
                url=url,
                num_pages=len(web_pages),
            )
            return web_pages

        except Exception as e:
            logger.error("Failed to scrape URL with Firecrawl", url=url, error=str(e))
            raise


class PlaywrightScraper:
    """Web scraper using Playwright for fallback scraping."""

    async def scrape(self, url: str, crawl_depth: int = 1) -> list[WebPage]:
        """Scrape URL using Playwright."""
        try:
            from playwright.async_api import async_playwright

            logger.info("Scraping URL with Playwright", url=url)

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (compatible; RAGBot/1.0)"
                )
                page = await context.new_page()

                # Navigate to URL
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)

                # Wait for content to load
                await page.wait_for_timeout(2000)

                # Extract title and content
                title = await page.title()
                content = await page.inner_text("body")

                await browser.close()

                web_page = WebPage(url=url, content=content, title=title)

                logger.info(
                    "Successfully scraped URL",
                    url=url,
                    title=title,
                    content_length=len(content),
                )

                # For simplicity, only scrape single page with Playwright
                # For multi-page crawling, would need to extract and follow links
                return [web_page]

        except Exception as e:
            logger.error("Failed to scrape URL with Playwright", url=url, error=str(e))
            raise


def get_web_scraper() -> WebScraper:
    """Get configured web scraper based on settings."""
    settings = get_settings()

    if settings.web_scraper_type == "firecrawl":
        if not settings.firecrawl_api_key:
            logger.warning("Firecrawl API key not set, falling back to Playwright")
            return PlaywrightScraper()
        return FirecrawlScraper(api_key=settings.firecrawl_api_key)
    else:
        return PlaywrightScraper()


async def scrape_url(url: str, crawl_depth: int = 1) -> list[WebPage]:
    """Scrape URL and return list of pages."""
    scraper = get_web_scraper()
    return await scraper.scrape(url, crawl_depth)
