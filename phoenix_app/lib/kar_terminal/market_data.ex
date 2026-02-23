defmodule KarTerminal.MarketData do
  @moduledoc """
  GenServer that periodically fetches regime predictions from the HMM service
  and broadcasts updates via PubSub. Also generates simulated real-time
  price ticks for demo purposes.
  """
  use GenServer
  require Logger

  @default_tickers ["GOOG", "AMZN", "MSFT"]
  @tick_interval 3_000
  @predict_interval 60_000

  # --- Public API ---

  def start_link(_opts) do
    GenServer.start_link(__MODULE__, %{}, name: __MODULE__)
  end

  def get_state do
    GenServer.call(__MODULE__, :get_state)
  end

  def force_refresh do
    GenServer.cast(__MODULE__, :force_refresh)
  end

  # --- Callbacks ---

  @impl true
  def init(_) do
    state = %{
      tickers: @default_tickers,
      predictions: %{},
      ticker_data: %{},
      backtest: nil,
      last_prices: %{},
      tick_count: 0,
      hmm_ready: false
    }

    # Schedule first prediction fetch after a delay to let HMM service start
    Process.send_after(self(), :fetch_predictions, 10_000)
    # Start simulated ticks immediately
    Process.send_after(self(), :generate_tick, @tick_interval)

    Logger.info("MarketData GenServer started for tickers: #{inspect(@default_tickers)}")
    {:ok, state}
  end

  @impl true
  def handle_call(:get_state, _from, state) do
    {:reply, state, state}
  end

  @impl true
  def handle_cast(:force_refresh, state) do
    send(self(), :fetch_predictions)
    {:noreply, state}
  end

  @impl true
  def handle_info(:fetch_predictions, state) do
    new_state = do_fetch_predictions(state)
    Process.send_after(self(), :fetch_predictions, @predict_interval)
    {:noreply, new_state}
  end

  @impl true
  def handle_info(:generate_tick, state) do
    new_state = generate_simulated_tick(state)
    Process.send_after(self(), :generate_tick, @tick_interval)
    {:noreply, new_state}
  end

  # --- Internal ---

  defp do_fetch_predictions(state) do
    hmm_url = Application.get_env(:kar_terminal, :hmm_service_url, "http://hmm_service:8000")

    case Req.post("#{hmm_url}/predict",
           json: %{tickers: state.tickers, window: 60},
           receive_timeout: 30_000
         ) do
      {:ok, %{status: 200, body: body}} ->
        predictions =
          body["results"]
          |> Enum.map(fn r ->
            {r["ticker"],
             %{
               regime: r["regime"],
               regime_id: r["regime_id"],
               confidence: r["confidence"],
               action: r["action"],
               regime_probabilities: r["regime_probabilities"]
             }}
          end)
          |> Map.new()

        ticker_data =
          body["ticker_data"]
          |> Enum.map(fn td -> {td["ticker"], td} end)
          |> Map.new()

        # Initialize last_prices from most recent close
        last_prices =
          Enum.map(ticker_data, fn {ticker, td} ->
            last_close = List.last(td["close"]) || 100.0
            {ticker, last_close}
          end)
          |> Map.new()

        new_state = %{
          state
          | predictions: predictions,
            ticker_data: ticker_data,
            last_prices: Map.merge(state.last_prices, last_prices),
            hmm_ready: true
        }

        Phoenix.PubSub.broadcast(
          KarTerminal.PubSub,
          "market:updates",
          {:predictions_updated, predictions, ticker_data}
        )

        Logger.info("Predictions updated for #{inspect(Map.keys(predictions))}")
        new_state

      {:ok, %{status: status, body: body}} ->
        Logger.warning("HMM service returned #{status}: #{inspect(body)}")
        state

      {:error, reason} ->
        Logger.warning("HMM service unreachable: #{inspect(reason)}")
        state
    end
  end

  defp generate_simulated_tick(state) do
    tick_count = state.tick_count + 1

    ticks =
      Enum.map(state.tickers, fn ticker ->
        last_price = Map.get(state.last_prices, ticker, 150.0)

        # Random walk with slight mean reversion
        change_pct = :rand.normal() * 0.003
        new_price = last_price * (1 + change_pct)
        new_price = Float.round(new_price, 2)

        volume = trunc(100_000 + :rand.normal() * 20_000)

        {ticker,
         %{
           price: new_price,
           change: Float.round(change_pct * 100, 4),
           volume: max(volume, 0),
           timestamp: DateTime.utc_now() |> DateTime.to_iso8601()
         }}
      end)
      |> Map.new()

    new_last_prices =
      Enum.map(ticks, fn {ticker, tick} -> {ticker, tick.price} end)
      |> Map.new()

    Phoenix.PubSub.broadcast(
      KarTerminal.PubSub,
      "market:ticks",
      {:price_tick, ticks}
    )

    %{
      state
      | last_prices: Map.merge(state.last_prices, new_last_prices),
        tick_count: tick_count
    }
  end
end
