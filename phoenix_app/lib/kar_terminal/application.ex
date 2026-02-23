defmodule KarTerminal.Application do
  @moduledoc false

  use Application

  @impl true
  def start(_type, _args) do
    children = [
      KarTerminalWeb.Telemetry,
      KarTerminal.Repo,
      {DNSCluster, query: Application.get_env(:kar_terminal, :dns_cluster_query) || :ignore},
      {Phoenix.PubSub, name: KarTerminal.PubSub},
      KarTerminal.MarketData,
      KarTerminalWeb.Endpoint
    ]

    opts = [strategy: :one_for_one, name: KarTerminal.Supervisor]
    Supervisor.start_link(children, opts)
  end

  @impl true
  def config_change(changed, _new, removed) do
    KarTerminalWeb.Endpoint.config_change(changed, removed)
    :ok
  end
end
