import Config

config :kar_terminal,
  ecto_repos: [KarTerminal.Repo],
  generators: [timestamp_type: :utc_datetime]

config :kar_terminal, KarTerminalWeb.Endpoint,
  url: [host: "localhost"],
  adapter: Bandit.PhoenixAdapter,
  render_errors: [
    formats: [html: KarTerminalWeb.ErrorHTML, json: KarTerminalWeb.ErrorJSON],
    layout: false
  ],
  pubsub_server: KarTerminal.PubSub,
  live_view: [signing_salt: "kart3rm1n4l"]

config :kar_terminal, :hmm_service_url, "http://hmm_service:8000"

config :esbuild,
  version: "0.21.5",
  kar_terminal: [
    args: ~w(js/app.js --bundle --target=es2017 --outdir=../priv/static/assets --external:/fonts/* --external:/images/*),
    cd: Path.expand("../assets", __DIR__),
    env: %{"NODE_PATH" => Path.expand("../deps", __DIR__)}
  ]

config :tailwind,
  version: "3.4.17",
  kar_terminal: [
    args: ~w(
      --config=tailwind.config.js
      --input=css/app.css
      --output=../priv/static/assets/app.css
    ),
    cd: Path.expand("../assets", __DIR__)
  ]

config :logger, :console,
  format: "$time $metadata[$level] $message\n",
  metadata: [:request_id]

config :phoenix, :json_library, Jason

import_config "#{config_env()}.exs"
