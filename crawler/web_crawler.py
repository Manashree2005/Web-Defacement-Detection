
import requests
import socket
import ipaddress

from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin


def validate_url(url):
    """Allow only public HTTP/HTTPS website addresses."""

    try:
        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are allowed.")

        if not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Invalid website URL.")

        if parsed.port not in (None, 80, 443):
            raise ValueError("Only standard web ports are allowed.")

        addresses = socket.getaddrinfo(
            parsed.hostname, None, type=socket.SOCK_STREAM
        )

        if not addresses:
            raise ValueError("Website address could not be resolved.")

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                raise ValueError("Private or restricted addresses are blocked.")

        return parsed

    except (ValueError, socket.gaierror) as error:
        raise ValueError(f"URL validation failed: {error}")


def crawl_website(url):
    """Fetch and extract webpage content."""

    headers = {
        "User-Agent": "WebGuardAI/1.0 (Authorized Security Scanner)"
    }

    session = requests.Session()
    session.trust_env = False

    try:
        current_url = url

        # Manually validate redirects to avoid unsafe destinations.
        for _ in range(6):
            validate_url(current_url)

            response = session.get(
                current_url,
                headers=headers,
                timeout=(5, 15),
                allow_redirects=False,
                stream=True
            )

            if response.is_redirect or response.is_permanent_redirect:
                location = response.headers.get("Location")
                response.close()

                if not location:
                    raise ValueError("Invalid redirect.")

                current_url = urljoin(current_url, location)
                continue

            response.raise_for_status()

            content_type = response.headers.get("Content-Type", "")

            if "text/html" not in content_type.lower():
                response.close()
                raise ValueError("The URL did not return an HTML webpage.")

            content_length = response.headers.get("Content-Length")

            if content_length and int(content_length) > 2_000_000:
                response.close()
                raise ValueError("Webpage is too large to scan.")

            chunks = []
            total_size = 0

            for chunk in response.iter_content(chunk_size=8192):
                total_size += len(chunk)

                if total_size > 2_000_000:
                    raise ValueError("Webpage exceeds the size limit.")

                chunks.append(chunk)

            html = b"".join(chunks)
            response.close()

            break
        else:
            raise ValueError("Too many redirects.")

        soup = BeautifulSoup(html, "html.parser")

        # Extract page title
        title = soup.title.get_text(strip=True) if soup.title else ""

        # Extract meta description
        meta = soup.find("meta", attrs={"name": "description"})
        description = meta.get("content", "") if meta else ""

        # Remove non-visible or irrelevant elements
        for element in soup([
            "script", "style", "noscript", "svg"
        ]):
            element.decompose()

        # Extract visible webpage text
        text = soup.get_text(separator=" ", strip=True)

        return {
            "url": current_url,
            "title": title,
            "description": description,
            "text": text[:20000],
            "links_count": len(soup.find_all("a", href=True)),
            "forms_count": len(soup.find_all("form")),
            "scripts_count": len(html.decode(
                response.encoding or "utf-8",
                errors="replace"
            ).lower().split("<script")),
            "status": "success"
        }

    except requests.RequestException as error:
        return {
            "url": url,
            "status": "error",
            "message": str(error)
        }

    except (ValueError, OSError) as error:
        return {
            "url": url,
            "status": "error",
            "message": str(error)
        }

    finally:
        session.close()
