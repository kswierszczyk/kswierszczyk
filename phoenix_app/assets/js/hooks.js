// ─── Dark Mode Hook ──────────────────────────────────────────────
export const DarkMode = {
  mounted() {
    this.updateDarkMode(this.el.dataset.dark === "true");

    this.handleEvent("toggle_dark_mode", ({ dark }) => {
      this.updateDarkMode(dark);
    });
  },

  updateDarkMode(dark) {
    if (dark) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  },
};

// ─── Regime color mapping ─────────────────────────────────────────
const REGIME_COLORS = {
  "Strong Bull": "rgba(16, 185, 129, 0.15)",
  Bull: "rgba(52, 211, 153, 0.12)",
  "Choppy Bull": "rgba(163, 230, 53, 0.10)",
  Sideways: "rgba(161, 161, 170, 0.08)",
  "Choppy Bear": "rgba(251, 146, 60, 0.10)",
  Bear: "rgba(248, 113, 113, 0.12)",
  Crash: "rgba(220, 38, 38, 0.15)",
};

const REGIME_LINE_COLORS = {
  "Strong Bull": "#10b981",
  Bull: "#34d399",
  "Choppy Bull": "#a3e635",
  Sideways: "#a1a1aa",
  "Choppy Bear": "#fb923c",
  Bear: "#f87171",
  Crash: "#dc2626",
};

// ─── Price Chart Hook (TradingView Lightweight Charts) ───────────
export const PriceChart = {
  mounted() {
    this.chart = null;
    this.candleSeries = null;
    this.volumeSeries = null;
    this.markers = [];
    this.ticker = this.el.dataset.ticker;

    this.initChart();

    this.handleEvent("predictions_updated", (data) => {
      this.updateChartData(data);
    });

    this.handleEvent("price_tick", (data) => {
      this.handleTick(data);
    });

    // Resize observer
    this.resizeObserver = new ResizeObserver(() => {
      if (this.chart) {
        this.chart.applyOptions({
          width: this.el.clientWidth,
          height: this.el.clientHeight,
        });
      }
    });
    this.resizeObserver.observe(this.el);
  },

  destroyed() {
    if (this.resizeObserver) this.resizeObserver.disconnect();
    if (this.chart) this.chart.remove();
  },

  initChart() {
    // Dynamically import lightweight-charts
    import("lightweight-charts").then(({ createChart }) => {
      const isDark = document.documentElement.classList.contains("dark");

      this.chart = createChart(this.el, {
        width: this.el.clientWidth,
        height: this.el.clientHeight,
        layout: {
          background: { type: "solid", color: isDark ? "#09090b" : "#fafafa" },
          textColor: isDark ? "#a1a1aa" : "#71717a",
          fontFamily: "Inter, system-ui, sans-serif",
        },
        grid: {
          vertLines: { color: isDark ? "#27272a" : "#e4e4e7" },
          horzLines: { color: isDark ? "#27272a" : "#e4e4e7" },
        },
        crosshair: {
          mode: 0,
          vertLine: { color: isDark ? "#52525b" : "#d4d4d8" },
          horzLine: { color: isDark ? "#52525b" : "#d4d4d8" },
        },
        rightPriceScale: {
          borderColor: isDark ? "#27272a" : "#e4e4e7",
        },
        timeScale: {
          borderColor: isDark ? "#27272a" : "#e4e4e7",
          timeVisible: false,
        },
      });

      this.candleSeries = this.chart.addCandlestickSeries({
        upColor: "#10b981",
        downColor: "#ef4444",
        borderUpColor: "#10b981",
        borderDownColor: "#ef4444",
        wickUpColor: "#10b981",
        wickDownColor: "#ef4444",
      });

      this.volumeSeries = this.chart.addHistogramSeries({
        priceFormat: { type: "volume" },
        priceScaleId: "volume",
      });

      this.chart.priceScale("volume").applyOptions({
        scaleMargins: { top: 0.8, bottom: 0 },
      });

      // Listen for dark mode changes
      this.handleEvent("toggle_dark_mode", ({ dark }) => {
        this.chart.applyOptions({
          layout: {
            background: { type: "solid", color: dark ? "#09090b" : "#fafafa" },
            textColor: dark ? "#a1a1aa" : "#71717a",
          },
          grid: {
            vertLines: { color: dark ? "#27272a" : "#e4e4e7" },
            horzLines: { color: dark ? "#27272a" : "#e4e4e7" },
          },
        });
      });
    });
  },

  updateChartData(data) {
    if (!this.chart || !this.candleSeries) return;

    const tickerData = (data.ticker_data || []).find(
      (td) => td.ticker === this.ticker
    );
    if (!tickerData) return;

    const candles = tickerData.dates.map((d, i) => ({
      time: d,
      open: tickerData.open[i],
      high: tickerData.high[i],
      low: tickerData.low[i],
      close: tickerData.close[i],
    }));

    const volumes = tickerData.dates.map((d, i) => ({
      time: d,
      value: tickerData.volume[i],
      color:
        tickerData.close[i] >= (tickerData.open[i] || tickerData.close[i])
          ? "rgba(16, 185, 129, 0.3)"
          : "rgba(239, 68, 68, 0.3)",
    }));

    this.candleSeries.setData(candles);
    this.volumeSeries.setData(volumes);

    // Add regime background markers
    if (tickerData.regime_labels) {
      const markers = [];
      let prevRegime = null;

      tickerData.regime_labels.forEach((regime, i) => {
        if (regime !== prevRegime) {
          markers.push({
            time: tickerData.dates[i],
            position: "aboveBar",
            color: REGIME_LINE_COLORS[regime] || "#a1a1aa",
            shape: "circle",
            text: regime.charAt(0),
          });
          prevRegime = regime;
        }
      });

      this.candleSeries.setMarkers(markers);
    }

    this.chart.timeScale().fitContent();
  },

  handleTick(data) {
    // Real-time ticks update handled by LiveView assigns
  },
};

// ─── Live Feed Hook (Real-time price ticker) ─────────────────────
export const LiveFeed = {
  mounted() {
    this.entries = [];
    this.maxEntries = 50;

    this.handleEvent("price_tick", ({ ticks }) => {
      Object.entries(ticks).forEach(([ticker, tick]) => {
        this.entries.unshift({
          ticker,
          price: tick.price.toFixed(2),
          change: tick.change,
          time: new Date(tick.timestamp).toLocaleTimeString(),
        });
      });

      // Trim to max entries
      if (this.entries.length > this.maxEntries) {
        this.entries = this.entries.slice(0, this.maxEntries);
      }

      this.render();
    });

    this.render();
  },

  render() {
    const isDark = document.documentElement.classList.contains("dark");

    if (this.entries.length === 0) {
      this.el.innerHTML = `
        <div class="flex items-center justify-center h-full text-sm text-zinc-400">
          Waiting for live data...
        </div>
      `;
      return;
    }

    this.el.innerHTML = `
      <div class="overflow-y-auto h-full p-3 space-y-1 font-mono text-xs">
        ${this.entries
          .map((e) => {
            const color =
              e.change >= 0
                ? isDark
                  ? "#34d399"
                  : "#059669"
                : isDark
                  ? "#f87171"
                  : "#dc2626";
            const arrow = e.change >= 0 ? "▲" : "▼";
            return `
            <div class="flex items-center justify-between py-1 px-2 rounded hover:bg-zinc-100 dark:hover:bg-zinc-800/50">
              <span class="font-semibold w-16">${e.ticker}</span>
              <span class="tabular-nums">\$${e.price}</span>
              <span style="color: ${color}" class="tabular-nums w-20 text-right">
                ${arrow} ${Math.abs(e.change).toFixed(3)}%
              </span>
              <span class="text-zinc-400 w-20 text-right">${e.time}</span>
            </div>
          `;
          })
          .join("")}
      </div>
    `;
  },
};

// ─── Backtest Chart Hook ─────────────────────────────────────────
export const BacktestChart = {
  mounted() {
    this.chart = null;
    this.el.innerHTML = `
      <div class="flex items-center justify-center h-full text-sm text-zinc-400">
        Backtesting data will appear after HMM model loads...
      </div>
    `;

    this.handleEvent("predictions_updated", () => {
      this.el.innerHTML = `
        <div class="flex items-center justify-center h-full text-sm text-zinc-400">
          Click "Refresh Predictions" to run backtest with latest data.
        </div>
      `;
    });
  },

  destroyed() {
    if (this.chart) this.chart.remove();
  },
};
