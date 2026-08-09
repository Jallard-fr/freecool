/**
 * Freecool Lovelace card.
 * Shows the ideal window state (open/closed) computed by the Freecool
 * integration, plus a badge telling whether the automatic routine is
 * currently enabled and required.
 */
(() => {
  const CARD_TAG = "freecool-card";
  const EDITOR_TAG = "freecool-card-editor";

  const CARD_STYLE = `
    :host { display: block; }
    ha-card { position: relative; padding: 16px; }
    .header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
    .title { font-size: 1.2em; font-weight: 500; color: var(--primary-text-color); }
    .badge {
      display: flex; align-items: center; justify-content: center;
      width: 36px; height: 36px; border-radius: 50%; cursor: pointer;
      background-color: var(--secondary-background-color, rgba(0,0,0,0.06));
      transition: background-color .2s ease, box-shadow .2s ease;
    }
    .badge ha-icon { color: var(--secondary-text-color); --mdc-icon-size: 20px; }
    .badge.active { background-color: var(--success-color, #4caf50); animation: freecool-pulse 1.6s ease-in-out infinite; }
    .badge.active ha-icon { color: #fff; }
    .badge.disabled ha-icon { color: var(--disabled-text-color, #bdbdbd); }
    @keyframes freecool-pulse {
      0%, 100% { box-shadow: 0 0 0 0 rgba(76,175,80,.5); }
      50% { box-shadow: 0 0 0 8px rgba(76,175,80,0); }
    }
    .content { display: flex; flex-direction: column; align-items: center; gap: 8px; }
    .window-visual {
      width: 96px; height: 96px; border-radius: 18px; display: flex;
      align-items: center; justify-content: center; cursor: pointer;
      background-color: rgba(128,128,128,0.1);
      transition: background-color .3s ease, transform .15s ease;
    }
    .window-visual:active { transform: scale(0.96); }
    .window-visual ha-icon { --mdc-icon-size: 56px; color: var(--secondary-text-color); }
    .window-visual.open { background-color: rgba(3,169,244,0.15); }
    .window-visual.open ha-icon { color: #03a9f4; }
    .window-visual.closed { background-color: rgba(120,120,120,0.12); }
    .window-visual.unknown ha-icon { color: var(--warning-color, #ff9800); }
    .state-label { font-size: 1.05em; font-weight: 500; color: var(--primary-text-color); }
    .temps { display: flex; gap: 20px; margin-top: 2px; color: var(--secondary-text-color); font-size: .95em; }
    .temp { display: flex; align-items: center; gap: 4px; }
    .temp ha-icon { --mdc-icon-size: 18px; }
  `;

  class FreecoolCard extends HTMLElement {
    static getConfigElement() {
      return document.createElement(EDITOR_TAG);
    }

    static getStubConfig(hass) {
      const find = (domain, keywords) => {
        if (!hass) return "";
        const entityIds = Object.keys(hass.states || {});
        const match = entityIds.find(
          (eid) =>
            eid.startsWith(`${domain}.`) &&
            eid.includes("freecool") &&
            keywords.some((k) => eid.includes(k))
        );
        return match || "";
      };
      return {
        type: `custom:${CARD_TAG}`,
        title: "Freecool",
        window_state_entity: find("binary_sensor", ["fenetre", "window", "etat"]),
        routine_active_entity: find("binary_sensor", ["routine"]),
        auto_switch_entity: find("switch", ["auto", "mode"]),
        theme: "",
      };
    }

    setConfig(config) {
      if (!config) {
        throw new Error("Configuration Freecool invalide");
      }
      this._config = { title: "Freecool", theme: "", ...config };
      this._buildCard();
      this._update();
    }

    set hass(hass) {
      this._hass = hass;
      this._update();
    }

    getCardSize() {
      return 3;
    }

    _buildCard() {
      if (this._built) return;
      const root = this.attachShadow({ mode: "open" });
      root.innerHTML = `
        <style>${CARD_STYLE}</style>
        <ha-card>
          <div class="header">
            <div class="title"></div>
            <div class="badge" id="badge" title="">
              <ha-icon id="badge-icon" icon="mdi:bell-sleep-outline"></ha-icon>
            </div>
          </div>
          <div class="content">
            <div class="window-visual" id="visual">
              <ha-icon id="window-icon" icon="mdi:window-closed-variant"></ha-icon>
            </div>
            <div class="state-label" id="state-label"></div>
            <div class="temps">
              <div class="temp">
                <ha-icon icon="mdi:home-thermometer-outline"></ha-icon>
                <span id="indoor-temp">—</span>
              </div>
              <div class="temp">
                <ha-icon icon="mdi:sun-thermometer-outline"></ha-icon>
                <span id="outdoor-temp">—</span>
              </div>
            </div>
          </div>
        </ha-card>
      `;

      this._els = {
        title: root.querySelector(".title"),
        badge: root.getElementById("badge"),
        badgeIcon: root.getElementById("badge-icon"),
        visual: root.getElementById("visual"),
        windowIcon: root.getElementById("window-icon"),
        stateLabel: root.getElementById("state-label"),
        indoorTemp: root.getElementById("indoor-temp"),
        outdoorTemp: root.getElementById("outdoor-temp"),
      };

      this._els.badge.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._toggleAuto();
      });
      this._els.visual.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._showMoreInfo(this._config.window_state_entity);
      });

      this._built = true;
    }

    _toggleAuto() {
      if (!this._hass || !this._config.auto_switch_entity) return;
      this._hass.callService("switch", "toggle", {
        entity_id: this._config.auto_switch_entity,
      });
    }

    _showMoreInfo(entityId) {
      if (!entityId) return;
      const event = new CustomEvent("hass-more-info", {
        detail: { entityId },
        bubbles: true,
        composed: true,
      });
      this.dispatchEvent(event);
    }

    _applyTheme() {
      if (!this._hass) return;
      const themeName = this._config.theme;
      const themes = this._hass.themes;
      if (!themeName) {
        return;
      }
      const themeData = themes && themes.themes && themes.themes[themeName];
      if (!themeData) return;

      let vars = themeData;
      if (themeData.modes) {
        const mode = themes.darkMode ? "dark" : "light";
        vars = { ...themeData, ...(themeData.modes[mode] || {}) };
      }
      Object.keys(vars).forEach((key) => {
        if (key === "modes") return;
        this.style.setProperty(`--${key}`, vars[key]);
      });
    }

    _update() {
      if (!this._built || !this._hass || !this._config) return;
      const hass = this._hass;
      const cfg = this._config;
      const els = this._els;

      this._applyTheme();
      els.title.textContent = cfg.title || "Freecool";

      const windowState = cfg.window_state_entity ? hass.states[cfg.window_state_entity] : undefined;
      const routineState = cfg.routine_active_entity ? hass.states[cfg.routine_active_entity] : undefined;
      const switchState = cfg.auto_switch_entity ? hass.states[cfg.auto_switch_entity] : undefined;

      if (!windowState) {
        els.windowIcon.setAttribute("icon", "mdi:help-circle-outline");
        els.stateLabel.textContent = "Entité non configurée";
        els.visual.className = "window-visual unknown";
      } else if (windowState.state === "on") {
        els.windowIcon.setAttribute("icon", "mdi:window-open-variant");
        els.stateLabel.textContent = "Ouvrez les fenêtres";
        els.visual.className = "window-visual open";
      } else {
        els.windowIcon.setAttribute("icon", "mdi:window-closed-variant");
        els.stateLabel.textContent = "Fenêtres fermées";
        els.visual.className = "window-visual closed";
      }

      const attrs = windowState ? windowState.attributes : {};
      els.indoorTemp.textContent =
        attrs.indoor_temperature != null ? `${attrs.indoor_temperature} °C` : "—";
      els.outdoorTemp.textContent =
        attrs.outdoor_temperature != null ? `${attrs.outdoor_temperature} °C` : "—";

      const autoOn = switchState ? switchState.state === "on" : null;
      const routineOn = routineState ? routineState.state === "on" : false;

      if (autoOn === false) {
        els.badgeIcon.setAttribute("icon", "mdi:radar");
        els.badge.className = "badge disabled";
        els.badge.title = "Routine automatique désactivée";
      } else if (routineOn) {
        els.badgeIcon.setAttribute("icon", "mdi:bell-ring");
        els.badge.className = "badge active";
        els.badge.title = "Action requise maintenant";
      } else {
        els.badgeIcon.setAttribute("icon", "mdi:bell-sleep-outline");
        els.badge.className = "badge standby";
        els.badge.title = "Aucune action requise actuellement";
      }
    }
  }

  const EDITOR_STYLE = `
    .form { display: flex; flex-direction: column; gap: 16px; padding: 8px 2px 2px; }
    .row { display: flex; flex-direction: column; gap: 4px; }
    label { font-size: .85em; color: var(--secondary-text-color); }
    select, input[type="text"] {
      padding: 9px 8px; border-radius: 4px; border: 1px solid var(--divider-color, #ccc);
      background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit;
    }
  `;

  class FreecoolCardEditor extends HTMLElement {
    setConfig(config) {
      this._config = { title: "Freecool", theme: "", ...config };
      this._maybeBuild();
    }

    set hass(hass) {
      this._hass = hass;
      this._maybeBuild();
    }

    _maybeBuild() {
      if (this._built || !this._hass || !this._config) return;
      this._built = true;
      this._build();
    }

    _entityOptions(domain) {
      const states = this._hass.states || {};
      return Object.keys(states)
        .filter((eid) => eid.startsWith(`${domain}.`))
        .sort()
        .map((eid) => `<option value="${eid}">${states[eid].attributes.friendly_name || eid}</option>`)
        .join("");
    }

    _themeOptions() {
      const themes = (this._hass.themes && this._hass.themes.themes) || {};
      return Object.keys(themes)
        .sort()
        .map((name) => `<option value="${name}">${name}</option>`)
        .join("");
    }

    _build() {
      const root = this.attachShadow({ mode: "open" });
      root.innerHTML = `
        <style>${EDITOR_STYLE}</style>
        <div class="form">
          <div class="row">
            <label>Titre de la carte</label>
            <input type="text" id="title" value="${this._config.title || ""}" />
          </div>
          <div class="row">
            <label>Capteur d'état idéal des fenêtres (binary_sensor)</label>
            <select id="window_state_entity">
              <option value="">— Aucune —</option>
              ${this._entityOptions("binary_sensor")}
            </select>
          </div>
          <div class="row">
            <label>Capteur de routine active (binary_sensor)</label>
            <select id="routine_active_entity">
              <option value="">— Aucune —</option>
              ${this._entityOptions("binary_sensor")}
            </select>
          </div>
          <div class="row">
            <label>Interrupteur du mode automatique (switch)</label>
            <select id="auto_switch_entity">
              <option value="">— Aucune —</option>
              ${this._entityOptions("switch")}
            </select>
          </div>
          <div class="row">
            <label>Thème de la carte</label>
            <select id="theme">
              <option value="">Thème par défaut</option>
              ${this._themeOptions()}
            </select>
          </div>
        </div>
      `;

      ["window_state_entity", "routine_active_entity", "auto_switch_entity", "theme"].forEach((field) => {
        const el = root.getElementById(field);
        el.value = this._config[field] || "";
        el.addEventListener("change", (ev) => {
          this._updateConfig(field, ev.target.value);
        });
      });

      const titleEl = root.getElementById("title");
      titleEl.addEventListener("input", (ev) => {
        this._updateConfig("title", ev.target.value);
      });
    }

    _updateConfig(field, value) {
      this._config = { ...this._config, [field]: value };
      const event = new CustomEvent("config-changed", {
        detail: { config: this._config },
        bubbles: true,
        composed: true,
      });
      this.dispatchEvent(event);
    }
  }

  if (!customElements.get(CARD_TAG)) {
    customElements.define(CARD_TAG, FreecoolCard);
  }
  if (!customElements.get(EDITOR_TAG)) {
    customElements.define(EDITOR_TAG, FreecoolCardEditor);
  }

  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === CARD_TAG)) {
    window.customCards.push({
      type: CARD_TAG,
      name: "Freecool",
      description: "Routine intelligente d'ouverture/fermeture des fenêtres pour rafraîchir la maison.",
      preview: true,
    });
  }
})();
