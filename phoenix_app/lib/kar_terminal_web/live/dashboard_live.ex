defmodule KarTerminalWeb.DashboardLive do
  use KarTerminalWeb, :live_view

  import KarTerminalWeb.CoreComponents

  @default_tickers ["GOOG", "AMZN", "MSFT"]

  @impl true
  def mount(_params, _session, socket) do
    if connected?(socket) do
      Phoenix.PubSub.subscribe(KarTerminal.PubSub, "market:updates")
      Phoenix.PubSub.subscribe(KarTerminal.PubSub, "market:ticks")
    end

    # Get initial state from MarketData GenServer
    market_state = KarTerminal.MarketData.get_state()

    {:ok,
     assign(socket,
       page_title: "Dashboard",
       tickers: @default_tickers,
       active_ticker: "GOOG",
       dark_mode: true,
       predictions: market_state.predictions,
       ticker_data: market_state.ticker_data,
       backtest: market_state.backtest,
       live_prices: market_state.last_prices,
       price_history: init_price_history(@default_tickers),
       hmm_ready: market_state.hmm_ready,
       active_tab: "overview",
       sidebar_open: true
     )}
  end

  @impl true
  def handle_info({:predictions_updated, predictions, ticker_data}, socket) do
    {:noreply,
     socket
     |> assign(:predictions, predictions)
     |> assign(:ticker_data, ticker_data)
     |> assign(:hmm_ready, true)
     |> push_event("predictions_updated", %{
       ticker_data: ticker_data,
       predictions: predictions
     })}
  end

  @impl true
  def handle_info({:price_tick, ticks}, socket) do
    new_prices =
      Enum.map(ticks, fn {ticker, tick} -> {ticker, tick.price} end)
      |> Map.new()

    # Append to price history (keep last 200 ticks per ticker)
    new_history =
      Enum.reduce(ticks, socket.assigns.price_history, fn {ticker, tick}, acc ->
        existing = Map.get(acc, ticker, [])

        updated =
          (existing ++ [%{price: tick.price, time: tick.timestamp, change: tick.change}])
          |> Enum.take(-200)

        Map.put(acc, ticker, updated)
      end)

    {:noreply,
     socket
     |> assign(:live_prices, Map.merge(socket.assigns.live_prices, new_prices))
     |> assign(:price_history, new_history)
     |> push_event("price_tick", %{ticks: ticks})}
  end

  @impl true
  def handle_event("toggle_dark_mode", _params, socket) do
    {:noreply,
     socket
     |> assign(:dark_mode, !socket.assigns.dark_mode)
     |> push_event("toggle_dark_mode", %{dark: !socket.assigns.dark_mode})}
  end

  @impl true
  def handle_event("select_ticker", %{"ticker" => ticker}, socket) do
    {:noreply, assign(socket, :active_ticker, ticker)}
  end

  @impl true
  def handle_event("switch_tab", %{"tab" => tab}, socket) do
    {:noreply, assign(socket, :active_tab, tab)}
  end

  @impl true
  def handle_event("refresh_data", _params, socket) do
    KarTerminal.MarketData.force_refresh()
    {:noreply, put_flash(socket, :info, "Refreshing regime predictions...")}
  end

  @impl true
  def handle_event("toggle_sidebar", _params, socket) do
    {:noreply, assign(socket, :sidebar_open, !socket.assigns.sidebar_open)}
  end

  # ─── Helpers ────────────────────────────────────────────────────

  defp init_price_history(tickers) do
    Enum.map(tickers, fn t -> {t, []} end) |> Map.new()
  end

  defp get_prediction(predictions, ticker) do
    Map.get(predictions, ticker, %{
      regime: "Loading...",
      regime_id: -1,
      confidence: 0.0,
      action: "Inactive",
      regime_probabilities: %{}
    })
  end

  defp format_price(nil), do: "—"
  defp format_price(price) when is_float(price), do: :erlang.float_to_binary(price, decimals: 2)
  defp format_price(price), do: "#{price}"

  defp price_change_class(history) do
    case history do
      [_ | _] ->
        last = List.last(history)

        if last.change >= 0,
          do: "text-emerald-500",
          else: "text-red-500"

      _ ->
        "text-zinc-500"
    end
  end

  defp last_change(history) do
    case history do
      [_ | _] ->
        last = List.last(history)
        sign = if last.change >= 0, do: "+", else: ""
        "#{sign}#{:erlang.float_to_binary(last.change, decimals: 2)}%"

      _ ->
        "—"
    end
  end

  defp regime_badge_variant(regime) do
    case regime do
      r when r in ["Strong Bull", "Bull"] -> "bull"
      "Choppy Bull" -> "warning"
      "Sideways" -> "neutral"
      r when r in ["Choppy Bear", "Bear", "Crash"] -> "bear"
      _ -> "default"
    end
  end

  defp tab_class(active_tab, tab) do
    base = "px-4 py-2 text-sm font-medium rounded-lg transition-colors cursor-pointer"

    if active_tab == tab do
      "#{base} bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
    else
      "#{base} text-zinc-500 hover:text-zinc-900 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:text-zinc-100 dark:hover:bg-zinc-800"
    end
  end

  defp regime_dot_color("Strong Bull"), do: "bg-emerald-500"
  defp regime_dot_color("Bull"), do: "bg-emerald-400"
  defp regime_dot_color("Choppy Bull"), do: "bg-lime-400"
  defp regime_dot_color("Sideways"), do: "bg-zinc-400"
  defp regime_dot_color("Choppy Bear"), do: "bg-orange-400"
  defp regime_dot_color("Bear"), do: "bg-red-400"
  defp regime_dot_color("Crash"), do: "bg-red-600"
  defp regime_dot_color(_), do: "bg-zinc-400"

  defp regime_bar_color("Strong Bull"), do: "bg-emerald-500"
  defp regime_bar_color("Bull"), do: "bg-emerald-400"
  defp regime_bar_color("Choppy Bull"), do: "bg-lime-400"
  defp regime_bar_color("Sideways"), do: "bg-zinc-400"
  defp regime_bar_color("Choppy Bear"), do: "bg-orange-400"
  defp regime_bar_color("Bear"), do: "bg-red-400"
  defp regime_bar_color("Crash"), do: "bg-red-600"
  defp regime_bar_color(_), do: "bg-zinc-400"

  defp action_badge_variant("Aggressive"), do: "bull"
  defp action_badge_variant("Moderate"), do: "warning"
  defp action_badge_variant("Defensive"), do: "bear"
  defp action_badge_variant("Inactive"), do: "neutral"
  defp action_badge_variant(_), do: "default"

  defp default_leverage("Strong Bull"), do: "2.0"
  defp default_leverage("Bull"), do: "1.5"
  defp default_leverage("Choppy Bull"), do: "1.0"
  defp default_leverage("Sideways"), do: "0.0"
  defp default_leverage("Choppy Bear"), do: "0.5"
  defp default_leverage("Bear"), do: "0.25"
  defp default_leverage("Crash"), do: "0.0"
  defp default_leverage(_), do: "0.0"
end
