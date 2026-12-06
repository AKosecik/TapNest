"""Ayar sayfasını uygulamanın kendi penceresinde açar (macOS)."""
from __future__ import annotations

TITLE = "TapNest"


def run(port: int) -> None:
    import webview
    from AppKit import NSApplication, NSApplicationActivationPolicyRegular

    # Simge uygulaması Dock'ta görünmez; pencere açıkken Dock ve Cmd+Tab'ta görünsün.
    NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyRegular)
    webview.create_window(TITLE, f"http://localhost:{port}/editor", width=1180, height=780,
                          min_size=(760, 520))
    webview.start()
