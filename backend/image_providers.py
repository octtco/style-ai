from __future__ import annotations

import base64
from dataclasses import dataclass
import io
import ipaddress
from pathlib import Path
import socket
import time
from typing import Any, Optional
from urllib.parse import urlparse

import httpx
from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = 40_000_000
MIN_OUTPUT_DIMENSION = 64
DOWNLOAD_CHUNK_SIZE = 64 * 1024


class ImageProviderError(RuntimeError):
    """Structured error carrying whether a failure is safe to retry before billing."""

    def __init__(self, message: str, *, error_code: str = "provider_error", retryable: bool = False) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.retryable = retryable


@dataclass(frozen=True)
class ImageConfig:
    base_url: str
    api_key: str
    model: str
    protocol: str = "images_edits"  # images_edits | chat_image
    size: str = "1024x1024"
    quality: Optional[str] = None
    timeout_seconds: float = 90.0
    max_output_bytes: int = 15 * 1024 * 1024
    allowed_download_hosts: tuple[str, ...] = ()


@dataclass(frozen=True)
class GeneratedImage:
    data: bytes
    width: int
    height: int
    mime_type: str
    model: str
    protocol: str
    elapsed_ms: int
    usage: Optional[dict[str, Any]] = None
    cost: Optional[float] = None


def parse_allowed_hosts(raw: str) -> tuple[str, ...]:
    hosts: list[str] = []
    for part in (raw or "").split(","):
        cleaned = part.strip().lower()
        if cleaned:
            hosts.append(cleaned)
    return tuple(dict.fromkeys(hosts))


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    )


def validate_remote_image_url(url: str, allowed_hosts: tuple[str, ...]) -> str:
    """Strictly validate remote image URL against HTTPS, allowlist, and private-IP SSRF."""
    if not isinstance(url, str) or not url.strip():
        raise ImageProviderError("远程图片地址无效", error_code="invalid_remote_url")
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "https":
        raise ImageProviderError("仅允许 HTTPS 远程图片地址", error_code="insecure_remote_url")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ImageProviderError("远程图片地址缺少主机名", error_code="invalid_remote_url")
    if not allowed_hosts:
        raise ImageProviderError(
            "未配置允许下载的图片域名白名单（STYLE_AI_IMAGE_ALLOWED_DOWNLOAD_HOSTS）",
            error_code="remote_host_not_allowed",
        )
    if host not in allowed_hosts:
        raise ImageProviderError("远程图片域名不在允许白名单内", error_code="remote_host_not_allowed")
    if host in {"localhost", "localhost.localdomain"}:
        raise ImageProviderError("禁止访问本地回环地址", error_code="ssrf_blocked")

    # Reject raw IP literals that are private/loopback/reserved
    try:
        ipaddress.ip_address(host)
        if _is_forbidden_ip(host):
            raise ImageProviderError("禁止访问私有或保留 IP 地址", error_code="ssrf_blocked")
    except ValueError:
        # Hostname: resolve and inspect every returned IP
        try:
            infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise ImageProviderError("远程图片域名解析失败", error_code="dns_failed") from exc
        if not infos:
            raise ImageProviderError("远程图片域名未解析到有效地址", error_code="dns_failed")
        for info in infos:
            ip_addr = info[4][0]
            if _is_forbidden_ip(ip_addr):
                raise ImageProviderError("远程图片域名解析到了私有或保留 IP", error_code="ssrf_blocked")

    return url.strip()


def validate_and_convert_to_png(raw: bytes, max_output_bytes: int) -> tuple[bytes, int, int]:
    """Validate image bytes, check dimensions/decompression bounds, and transcode to PNG."""
    if not raw:
        raise ImageProviderError("图像服务返回空数据", error_code="empty_image")
    if len(raw) > max_output_bytes:
        raise ImageProviderError("生成图片体积超过上限", error_code="image_too_large")

    try:
        with Image.open(io.BytesIO(raw)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(raw)) as opened:
            transposed = ImageOps.exif_transpose(opened)
            width, height = transposed.size
            if width < MIN_OUTPUT_DIMENSION or height < MIN_OUTPUT_DIMENSION:
                raise ImageProviderError("生成图片分辨率过低", error_code="image_too_small")
            rgb = transposed.convert("RGB")
            buf = io.BytesIO()
            rgb.save(buf, format="PNG", optimize=True)
            png_bytes = buf.getvalue()
    except ImageProviderError:
        raise
    except Image.DecompressionBombError as exc:
        raise ImageProviderError("生成图片像素尺寸超过安全限制", error_code="decompression_bomb") from exc
    except Exception as exc:
        raise ImageProviderError("生成图片字节已损坏或格式不支持", error_code="corrupt_image") from exc

    if len(png_bytes) > max_output_bytes:
        raise ImageProviderError("转码后的 PNG 图片超过体积上限", error_code="image_too_large")
    return png_bytes, width, height


def _decode_data_uri(uri: str) -> bytes:
    if "," not in uri:
        raise ImageProviderError("图像 Data URI 格式无效", error_code="invalid_data_uri")
    header, b64_part = uri.split(",", 1)
    if ";base64" not in header.lower() or not header.lower().startswith("data:image/"):
        raise ImageProviderError("仅支持 base64 图像 Data URI", error_code="invalid_data_uri")
    try:
        return base64.b64decode(b64_part, validate=False)
    except Exception as exc:
        raise ImageProviderError("图像 Base64 解码失败", error_code="invalid_base64") from exc


def _extract_cost(usage: Any) -> Optional[float]:
    if not isinstance(usage, dict):
        return None
    for key in ("cost", "total_cost", "cost_usd"):
        val = usage.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
    return None


async def _download_remote_image(
    url: str,
    config: ImageConfig,
    download_client: Optional[httpx.AsyncClient] = None,
) -> bytes:
    validated_url = validate_remote_image_url(url, config.allowed_download_hosts)

    async def _fetch(http: httpx.AsyncClient) -> bytes:
        try:
            async with http.stream("GET", validated_url, follow_redirects=False) as resp:
                if 300 <= resp.status_code < 400:
                    raise ImageProviderError("拒绝未经验证的远程图片重定向", error_code="redirect_blocked")
                resp.raise_for_status()
                buf = bytearray()
                async for chunk in resp.aiter_bytes(DOWNLOAD_CHUNK_SIZE):
                    buf.extend(chunk)
                    if len(buf) > config.max_output_bytes:
                        raise ImageProviderError("远程图片体积超过上限", error_code="image_too_large")
                return bytes(buf)
        except ImageProviderError:
            raise
        except httpx.TimeoutException as exc:
            raise ImageProviderError("下载远程生成图片超时", error_code="download_timeout") from exc
        except httpx.HTTPStatusError as exc:
            raise ImageProviderError(
                f"下载远程生成图片失败（HTTP {exc.response.status_code}）",
                error_code=f"download_http_{exc.response.status_code}",
            ) from exc
        except httpx.HTTPError as exc:
            raise ImageProviderError("下载远程生成图片时网络异常", error_code="download_network_error") from exc

    if download_client is not None:
        return await _fetch(download_client)

    timeout = httpx.Timeout(config.timeout_seconds, connect=15.0)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as isolated_client:
        return await _fetch(isolated_client)


async def _resolve_image_reference(
    *,
    b64_json: Optional[str] = None,
    url: Optional[str] = None,
    config: ImageConfig,
    download_client: Optional[httpx.AsyncClient] = None,
) -> bytes:
    if isinstance(b64_json, str) and b64_json.strip():
        try:
            return base64.b64decode(b64_json.strip(), validate=False)
        except Exception as exc:
            raise ImageProviderError("图像 b64_json 解码失败", error_code="invalid_base64") from exc

    if isinstance(url, str) and url.strip():
        cleaned = url.strip()
        if cleaned.lower().startswith("data:image/"):
            return _decode_data_uri(cleaned)
        return await _download_remote_image(cleaned, config, download_client=download_client)

    raise ImageProviderError("图像响应缺少可用的图片数据", error_code="missing_image_data")


def _extract_images_edits_item(body: dict[str, Any]) -> tuple[Optional[str], Optional[str]]:
    for container_key in ("data", "output"):
        items = body.get(container_key)
        if isinstance(items, dict):
            items = [items]
        if isinstance(items, list) and items:
            first = items[0]
            if not isinstance(first, dict):
                raise ImageProviderError("图像服务响应元素格式无效", error_code="invalid_response_item")
            b64_val = first.get("b64_json")
            url_val = first.get("url") or first.get("image_url")
            if isinstance(url_val, dict):
                url_val = url_val.get("url")
            if b64_val or url_val:
                return (
                    b64_val if isinstance(b64_val, str) else None,
                    url_val if isinstance(url_val, str) else None,
                )
    raise ImageProviderError("图像服务响应未包含图像数据", error_code="missing_image_data")


def _extract_chat_image_item(body: dict[str, Any]) -> tuple[Optional[str], Optional[str]]:
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ImageProviderError("多模态生图响应缺少 choices 字段", error_code="invalid_response")
    msg = choices[0].get("message")
    if not isinstance(msg, dict):
        raise ImageProviderError("多模态生图响应缺少 message 字段", error_code="invalid_response")

    # 1. OpenRouter / StyleKit format: message.images[]
    images = msg.get("images")
    if isinstance(images, list) and images:
        first = images[0]
        if isinstance(first, str) and first.strip():
            return None, first.strip()
        if isinstance(first, dict):
            b64_val = first.get("b64_json")
            img_url = first.get("image_url")
            if isinstance(img_url, dict):
                img_url = img_url.get("url")
            url_val = img_url or first.get("url")
            if b64_val or url_val:
                return (
                    b64_val if isinstance(b64_val, str) else None,
                    url_val if isinstance(url_val, str) else None,
                )

    # 2. Structured content blocks: message.content[] with type in (image_url, output_image, image)
    content = msg.get("content")
    if isinstance(content, list):
        for block in content:
            if not isinstance(block, dict):
                continue
            btype = str(block.get("type") or "").lower()
            if btype in {"image_url", "output_image", "image"}:
                b64_val = block.get("b64_json")
                img_url = block.get("image_url")
                if isinstance(img_url, dict):
                    img_url = img_url.get("url")
                url_val = img_url or block.get("url")
                if b64_val or url_val:
                    return (
                        b64_val if isinstance(b64_val, str) else None,
                        url_val if isinstance(url_val, str) else None,
                    )

    # Deliberately refuse regex scraping URLs out of plain text / Markdown
    raise ImageProviderError("多模态响应未包含结构化图像字段", error_code="missing_image_data")


async def generate_images_edits(
    client: httpx.AsyncClient,
    config: ImageConfig,
    source_image: Path,
    prompt: str,
    *,
    download_client: Optional[httpx.AsyncClient] = None,
) -> GeneratedImage:
    base_url = config.base_url.rstrip("/")
    if not base_url.startswith(("http://", "https://")):
        raise ImageProviderError("生图接口地址缺少 http/https 协议前缀", error_code="invalid_base_url")

    image_bytes = source_image.read_bytes()
    data: dict[str, str] = {
        "model": config.model,
        "prompt": prompt,
        "size": config.size,
        "n": "1",
    }
    if config.quality:
        data["quality"] = config.quality

    headers = {"Authorization": f"Bearer {config.api_key}"}
    files = {"image": (source_image.name, image_bytes, "image/jpeg")}

    t0 = time.monotonic()
    try:
        resp = await client.post(
            f"{base_url}/images/edits",
            headers=headers,
            data=data,
            files=files,
            timeout=httpx.Timeout(config.timeout_seconds, connect=15.0),
        )
    except httpx.ConnectError as exc:
        raise ImageProviderError("无法连接上游图像服务", error_code="connect_error", retryable=True) from exc
    except httpx.TimeoutException as exc:
        raise ImageProviderError("上游图像服务响应超时（状态未知，不自动重复计费）", error_code="timeout", retryable=False) from exc
    except httpx.HTTPError as exc:
        raise ImageProviderError("上游图像服务通信异常", error_code="network_error", retryable=False) from exc

    if resp.status_code >= 400:
        raise ImageProviderError(
            f"上游图像服务请求失败（HTTP {resp.status_code}）",
            error_code=f"http_{resp.status_code}",
            retryable=False,
        )

    try:
        body = resp.json()
    except ValueError as exc:
        raise ImageProviderError(
            f"图像服务返回了非 JSON 响应（HTTP {resp.status_code}）",
            error_code="non_json_response",
        ) from exc

    if not isinstance(body, dict):
        raise ImageProviderError("图像服务返回的 JSON 结构无效", error_code="invalid_response")

    b64_val, url_val = _extract_images_edits_item(body)
    raw_img = await _resolve_image_reference(
        b64_json=b64_val,
        url=url_val,
        config=config,
        download_client=download_client,
    )
    png_bytes, width, height = validate_and_convert_to_png(raw_img, config.max_output_bytes)
    elapsed_ms = int((time.monotonic() - t0) * 1000)
    usage = body.get("usage") if isinstance(body.get("usage"), dict) else None
    return GeneratedImage(
        data=png_bytes,
        width=width,
        height=height,
        mime_type="image/png",
        model=config.model,
        protocol="images_edits",
        elapsed_ms=elapsed_ms,
        usage=usage,
        cost=_extract_cost(usage),
    )


async def generate_chat_image(
    client: httpx.AsyncClient,
    config: ImageConfig,
    source_image: Path,
    prompt: str,
    *,
    download_client: Optional[httpx.AsyncClient] = None,
) -> GeneratedImage:
    base_url = config.base_url.rstrip("/")
    if not base_url.startswith(("http://", "https://")):
        raise ImageProviderError("生图接口地址缺少 http/https 协议前缀", error_code="invalid_base_url")

    data_uri = "data:image/jpeg;base64," + base64.b64encode(source_image.read_bytes()).decode("ascii")
    payload: dict[str, Any] = {
        "model": config.model,
        "modalities": ["image", "text"],
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": data_uri}},
                ],
            }
        ],
    }
    headers = {
        "Authorization": f"Bearer {config.api_key}",
        "Content-Type": "application/json",
    }

    t0 = time.monotonic()
    try:
        resp = await client.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=httpx.Timeout(config.timeout_seconds, connect=15.0),
        )
    except httpx.ConnectError as exc:
        raise ImageProviderError("无法连接上游图像服务", error_code="connect_error", retryable=True) from exc
    except httpx.TimeoutException as exc:
        raise ImageProviderError("上游图像服务响应超时（状态未知，不自动重复计费）", error_code="timeout", retryable=False) from exc
    except httpx.HTTPError as exc:
        raise ImageProviderError("上游图像服务通信异常", error_code="network_error", retryable=False) from exc

    if resp.status_code >= 400:
        raise ImageProviderError(
            f"上游图像服务请求失败（HTTP {resp.status_code}）",
            error_code=f"http_{resp.status_code}",
            retryable=False,
        )

    try:
        body = resp.json()
    except ValueError as exc:
        raise ImageProviderError(
            f"图像服务返回了非 JSON 响应（HTTP {resp.status_code}）",
            error_code="non_json_response",
        ) from exc

    if not isinstance(body, dict):
        raise ImageProviderError("图像服务返回的 JSON 结构无效", error_code="invalid_response")

    b64_val, url_val = _extract_chat_image_item(body)
    raw_img = await _resolve_image_reference(
        b64_json=b64_val,
        url=url_val,
        config=config,
        download_client=download_client,
    )
    png_bytes, width, height = validate_and_convert_to_png(raw_img, config.max_output_bytes)
    elapsed_ms = int((time.monotonic() - t0) * 1000)
    usage = body.get("usage") if isinstance(body.get("usage"), dict) else None
    return GeneratedImage(
        data=png_bytes,
        width=width,
        height=height,
        mime_type="image/png",
        model=config.model,
        protocol="chat_image",
        elapsed_ms=elapsed_ms,
        usage=usage,
        cost=_extract_cost(usage),
    )


async def generate_image(
    client: httpx.AsyncClient,
    config: ImageConfig,
    source_image: Path,
    prompt: str,
    *,
    download_client: Optional[httpx.AsyncClient] = None,
) -> GeneratedImage:
    protocol = (config.protocol or "images_edits").strip().lower()
    if protocol == "images_edits":
        return await generate_images_edits(client, config, source_image, prompt, download_client=download_client)
    if protocol == "chat_image":
        return await generate_chat_image(client, config, source_image, prompt, download_client=download_client)
    raise ImageProviderError(f"不支持的生图协议: {config.protocol}", error_code="unsupported_protocol")
