import reflex as rx

config = rx.Config(
    app_name="reflex_app",
    # Load .env so REFLEX_SECRET_KEY / AUTH_* are available to Reflex itself.
    env_file=".env",
    # Same port so `reflex run --env prod --single-port` works; README uses 3847.
    frontend_port=3847,
    backend_port=3847,
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
        # UploadPlugin is Reflex 0.12+; 0.11 serves /_upload when rx.upload is used.
        rx.plugins.RadixThemesPlugin(
            theme=rx.theme(
                appearance="light",
                has_background=True,
                accent_color="amber",
                gray_color="sand",
                radius="medium",
            )
        ),
    ],
)
