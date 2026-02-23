defmodule KarTerminalWeb.Router do
  use KarTerminalWeb, :router

  pipeline :browser do
    plug :accepts, ["html"]
    plug :fetch_session
    plug :fetch_live_flash
    plug :put_root_layout, html: {KarTerminalWeb.Layouts, :root}
    plug :protect_from_forgery
    plug :put_secure_browser_headers
  end

  pipeline :api do
    plug :accepts, ["json"]
  end

  scope "/", KarTerminalWeb do
    pipe_through :browser

    live "/", DashboardLive, :index
  end

  if Application.compile_env(:kar_terminal, :dev_routes) do
    import Phoenix.LiveDashboard.Router

    scope "/dev" do
      pipe_through :browser

      live_dashboard "/dashboard", metrics: KarTerminalWeb.Telemetry
    end
  end
end
