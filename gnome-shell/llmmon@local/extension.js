import St from 'gi://St';
import GLib from 'gi://GLib';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';

const STATUS_PATH = GLib.get_home_dir() + '/.cache/llmmon/status.json';
const SHOW_PATH = GLib.get_home_dir() + '/.cache/llmmon/show-window';
const REFRESH_SECONDS = 1;

export default class LLMMonitorExtension extends Extension {
    enable() {
        this._label = new St.Label({ text: '…', y_align: Clutter.ActorAlign.CENTER });
        this._indicator = new PanelMenu.Button(0.0, 'LLM Monitor', true);
        this._indicator.add_child(this._label);
        Main.panel.addToStatusArea('llmmon', this._indicator);

        this._indicator.connect('button-press-event', () => {
            this._requestShowWindow();
            return Clutter.EVENT_STOP;
        });

        this._refresh();
        this._timeoutId = GLib.timeout_add_seconds(
            GLib.PRIORITY_DEFAULT,
            REFRESH_SECONDS,
            () => {
                this._refresh();
                return GLib.SOURCE_CONTINUE;
            }
        );
    }

    disable() {
        if (this._timeoutId) {
            GLib.Source.remove(this._timeoutId);
            this._timeoutId = 0;
        }
        if (this._indicator) {
            this._indicator.destroy();
            this._indicator = null;
            this._label = null;
        }
    }

    _requestShowWindow() {
        try {
            GLib.file_set_contents(SHOW_PATH, '');
        } catch (e) {
            // не критично: окно просто не откроется
        }
    }

    _refresh() {
        let text = '—';
        try {
            const [ok, contents] = GLib.file_get_contents(STATUS_PATH);
            if (ok) {
                const json = typeof contents === 'string'
                    ? contents
                    : new TextDecoder('utf-8').decode(contents);
                text = this._format(JSON.parse(json));
            }
        } catch (e) {
            // статус ещё не записан или файл повреждён
        }
        if (this._label) {
            this._label.text = text;
        }
    }

    _format(data) {
        const gpu = data.gpu || {};
        const models = data.models || {};

        const util = gpu.utilization != null ? `${gpu.utilization}%` : '—';
        const vram = this._formatVram(gpu);
        const count = models.running != null ? models.running : 0;
        const modelsText = `${count} ${count === 1 ? 'model' : 'models'}`;

        return `GPU ${util} · ${vram} · ${modelsText}`;
    }

    _formatVram(gpu) {
        if (gpu.used_video_memory == null || gpu.total_video_memory == null) {
            return '—';
        }
        const used = (gpu.used_video_memory / 1024).toFixed(1);
        const total = (gpu.total_video_memory / 1024).toFixed(0);
        return `${used}/${total} GB`;
    }
}
