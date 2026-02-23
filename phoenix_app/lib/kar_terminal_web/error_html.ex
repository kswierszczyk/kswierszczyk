defmodule KarTerminalWeb.ErrorHTML do
  @moduledoc false
  use KarTerminalWeb, :html

  def render(template, _assigns) do
    Phoenix.Controller.status_message_from_template(template)
  end
end
