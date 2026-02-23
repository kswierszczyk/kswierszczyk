import Config

config :kar_terminal, KarTerminal.Repo,
  username: "postgres",
  password: "postgres",
  hostname: System.get_env("DATABASE_HOST", "localhost"),
  database: "kar_terminal_dev",
  stacktrace: true,
  show_sensitive_data_on_connection_error: true,
  pool_size: 10

config :kar_terminal, KarTerminalWeb.Endpoint,
  http: [ip: {0, 0, 0, 0}, port: 4000],
  check_origin: false,
  code_reloader: true,
  debug_errors: true,
  secret_key_base: "kart3rm1n4l_d3v_s3cr3t_k3y_b4s3_th4t_1s_l0ng_3n0ugh_f0r_ph03n1x_4pp",
  watchers: [
    esbuild: {Esbuild, :install_and_run, [:kar_terminal, ~w(--sourcemap=inline --watch)]},
    tailwind: {Tailwind, :install_and_run, [:kar_terminal, ~w(--watch)]}
  ]

config :kar_terminal, KarTerminalWeb.Endpoint,
  live_reload: [
    patterns: [
      ~r"priv/static/(?!uploads/).*(js|css|png|jpeg|jpg|gif|svg)$",
      ~r"lib/kar_terminal_web/(controllers|live|components)/.*(ex|heex)$"
    ]
  ]

config :kar_terminal, dev_routes: true

config :logger, :console, format: "[$level] $message\n"

config :phoenix, :stacktrace_depth, 20

config :phoenix, :plug_init_mode, :runtime
