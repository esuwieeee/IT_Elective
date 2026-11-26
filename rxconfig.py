import reflex as rx

config = rx.Config(
    app_name="reflex_app",
    # Dev mode uses both ports; prod --single-port serves on backend_port.
    frontend_port=3847,
    backend_port=3847,
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
        rx.plugins.RadixThemesPlugin(),
    ],
)
