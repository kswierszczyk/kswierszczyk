defmodule KarTerminal.Repo do
  use Ecto.Repo,
    otp_app: :kar_terminal,
    adapter: Ecto.Adapters.Postgres
end
