defmodule KarTerminalWeb.CoreComponents do
  @moduledoc """
  Core UI components inspired by shadcn/ui design system.
  Provides card, badge, button, and other primitives with
  Tailwind dark mode support and Robinhood-like styling.
  """
  use Phoenix.Component

  alias Phoenix.LiveView.JS

  # ─── Flash ──────────────────────────────────────────────────────

  attr :flash, :map, required: true
  attr :kind, :atom, values: [:info, :error], required: true
  attr :title, :string, default: nil
  attr :rest, :global

  slot :inner_block

  def flash(assigns) do
    ~H"""
    <div
      :if={msg = Phoenix.Flash.get(@flash, @kind)}
      id={"flash-#{@kind}"}
      phx-click={JS.push("lv:clear-flash", value: %{key: @kind}) |> JS.hide(to: "#flash-#{@kind}")}
      role="alert"
      class={[
        "fixed top-4 right-4 z-50 w-80 rounded-lg border p-4 shadow-lg",
        @kind == :info && "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950 dark:text-emerald-200",
        @kind == :error && "border-red-200 bg-red-50 text-red-800 dark:border-red-800 dark:bg-red-950 dark:text-red-200"
      ]}
      {@rest}
    >
      <p :if={@title} class="font-semibold text-sm"><%= @title %></p>
      <p class="text-sm"><%= msg %></p>
    </div>
    """
  end

  def flash_group(assigns) do
    ~H"""
    <.flash kind={:info} title="Info" flash={@flash} />
    <.flash kind={:error} title="Error" flash={@flash} />
    """
  end

  # ─── Card ───────────────────────────────────────────────────────

  attr :class, :string, default: ""
  slot :inner_block, required: true

  def card(assigns) do
    ~H"""
    <div class={[
      "rounded-xl border border-zinc-200 bg-white shadow-sm dark:border-zinc-800 dark:bg-zinc-900",
      @class
    ]}>
      <%= render_slot(@inner_block) %>
    </div>
    """
  end

  attr :class, :string, default: ""
  slot :inner_block, required: true

  def card_header(assigns) do
    ~H"""
    <div class={"flex flex-col space-y-1.5 p-4 pb-2 #{@class}"}>
      <%= render_slot(@inner_block) %>
    </div>
    """
  end

  attr :class, :string, default: ""
  slot :inner_block, required: true

  def card_content(assigns) do
    ~H"""
    <div class={"p-4 pt-0 #{@class}"}>
      <%= render_slot(@inner_block) %>
    </div>
    """
  end

  # ─── Badge ──────────────────────────────────────────────────────

  attr :variant, :string, default: "default"
  attr :class, :string, default: ""
  slot :inner_block, required: true

  def badge(assigns) do
    ~H"""
    <span class={[
      "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
      badge_variant(@variant),
      @class
    ]}>
      <%= render_slot(@inner_block) %>
    </span>
    """
  end

  defp badge_variant("default"), do: "bg-zinc-100 text-zinc-800 dark:bg-zinc-800 dark:text-zinc-200"
  defp badge_variant("success"), do: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200"
  defp badge_variant("warning"), do: "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200"
  defp badge_variant("danger"), do: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200"
  defp badge_variant("info"), do: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200"
  defp badge_variant("bull"), do: "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
  defp badge_variant("bear"), do: "bg-red-500/20 text-red-400 border border-red-500/30"
  defp badge_variant("neutral"), do: "bg-zinc-500/20 text-zinc-400 border border-zinc-500/30"
  defp badge_variant(_), do: badge_variant("default")

  # ─── Button ─────────────────────────────────────────────────────

  attr :type, :string, default: "button"
  attr :variant, :string, default: "default"
  attr :size, :string, default: "default"
  attr :class, :string, default: ""
  attr :rest, :global
  slot :inner_block, required: true

  def button(assigns) do
    ~H"""
    <button
      type={@type}
      class={[
        "inline-flex items-center justify-center rounded-lg font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50",
        button_variant(@variant),
        button_size(@size),
        @class
      ]}
      {@rest}
    >
      <%= render_slot(@inner_block) %>
    </button>
    """
  end

  defp button_variant("default"), do: "bg-zinc-900 text-white hover:bg-zinc-800 dark:bg-zinc-50 dark:text-zinc-900 dark:hover:bg-zinc-200"
  defp button_variant("outline"), do: "border border-zinc-200 bg-transparent hover:bg-zinc-100 dark:border-zinc-800 dark:hover:bg-zinc-800"
  defp button_variant("ghost"), do: "hover:bg-zinc-100 dark:hover:bg-zinc-800"
  defp button_variant("success"), do: "bg-emerald-600 text-white hover:bg-emerald-700"
  defp button_variant("danger"), do: "bg-red-600 text-white hover:bg-red-700"
  defp button_variant(_), do: button_variant("default")

  defp button_size("sm"), do: "h-8 px-3 text-xs"
  defp button_size("default"), do: "h-10 px-4 text-sm"
  defp button_size("lg"), do: "h-12 px-6 text-base"
  defp button_size(_), do: button_size("default")

  # ─── Stat Card ──────────────────────────────────────────────────

  attr :label, :string, required: true
  attr :value, :string, required: true
  attr :change, :string, default: nil
  attr :positive, :boolean, default: true

  def stat_card(assigns) do
    ~H"""
    <.card>
      <.card_content class="p-4">
        <p class="text-xs font-medium text-zinc-500 dark:text-zinc-400 uppercase tracking-wider">
          <%= @label %>
        </p>
        <p class="text-2xl font-bold mt-1 tabular-nums">
          <%= @value %>
        </p>
        <p :if={@change} class={[
          "text-xs font-medium mt-1",
          @positive && "text-emerald-600 dark:text-emerald-400",
          !@positive && "text-red-600 dark:text-red-400"
        ]}>
          <%= @change %>
        </p>
      </.card_content>
    </.card>
    """
  end

  # ─── Regime Indicator ───────────────────────────────────────────

  attr :regime, :string, required: true
  attr :confidence, :float, required: true
  attr :action, :string, required: true

  def regime_indicator(assigns) do
    ~H"""
    <div class="flex items-center gap-3">
      <div class={["w-3 h-3 rounded-full animate-pulse", regime_color(@regime)]}></div>
      <div>
        <p class="text-sm font-semibold"><%= @regime %></p>
        <p class="text-xs text-zinc-500 dark:text-zinc-400">
          <%= Float.round(@confidence * 100, 1) %>% confidence
        </p>
      </div>
      <.badge variant={action_variant(@action)}>
        <%= @action %>
      </.badge>
    </div>
    """
  end

  defp regime_color("Strong Bull"), do: "bg-emerald-500"
  defp regime_color("Bull"), do: "bg-emerald-400"
  defp regime_color("Choppy Bull"), do: "bg-lime-400"
  defp regime_color("Sideways"), do: "bg-zinc-400"
  defp regime_color("Choppy Bear"), do: "bg-orange-400"
  defp regime_color("Bear"), do: "bg-red-400"
  defp regime_color("Crash"), do: "bg-red-600"
  defp regime_color(_), do: "bg-zinc-400"

  defp action_variant("Aggressive"), do: "bull"
  defp action_variant("Moderate"), do: "warning"
  defp action_variant("Defensive"), do: "bear"
  defp action_variant("Inactive"), do: "neutral"
  defp action_variant(_), do: "default"
end
