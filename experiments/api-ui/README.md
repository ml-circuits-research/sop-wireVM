# External policy in the studio and comparison

The offline Chromium check exercises both API providers through the live editor and a mock network.
The assertions cover local defaults, recovery, consent, transcript export and key removal.
The API option requires a user key and an explicit model selection. Local policies retain their existing defaults.

## Use

In **Settings → API settings**, choose OpenAI or Anthropic. Choose Terra, Sol or Luna on OpenAI and Opus, Sonnet or Haiku on Anthropic. Use **Other model…** to enter a custom ID. Your provider account must offer the model over Chat Completions or Messages. Save the key and choose **apiLLM** in the response menu. Open a new chat. In **Compare models**, choose **apiLLM** in either pane. The other pane remains local. Switching an existing comparison to an external model requires consent to replay prior requests, each as a separate request.

The shared browser setting holds one provider, model ID and key per origin. The key is plain text in local storage and readable by other scripts on that origin. Use a restricted key on a trusted device. Saving a different provider replaces the previous credential. **Clear saved key** removes it. Clearing storage does not revoke a key with the provider.

The external worker loads the typed 66-operation menu and the local reader. It sends the current request, public world including diagram and session facts, available tool definitions, tool results and rejection reasons directly to the selected provider. A turn can incur several charges. The current world supplies all context. Earlier chat messages never enter the prompt. The browser ignores any saved history flag from earlier releases. Each provider decision must be one plain-text SOP wire or STOP. Tool definitions are presented as SOP contracts with available wire IDs. Provider-native function calling is disabled. Direct gestures remain local. Translated gestures follow the selected model. Save chat includes the model, raw parsed SOP proposals, results, rejection reasons, STOP and ratings. Invalid free-form provider prose is omitted. Treat this export and saved worlds as private.

## Reproduce

Run from the WireVM root with Node 22 and Chromium. Both distribution commands use the existing verified six-model site. The installer writes only the listed UI files and the browser engine modules. It leaves model archives, reader assets, SQLite data, release manifests and the default model choices untouched.

```sh
node experiments/api-ui/install.mjs ../nlu-demo/docs
node experiments/api-ui/install.mjs ../nlu-demo/docs --check
node ../nlu-demo/scripts/build.mjs
node experiments/api-ui/check-browser.mjs ../nlu-demo/docs
python3 tools/check-collections.py
npm test
(cd ../nlu-demo && node --test tests/*.test.mjs)
```

The browser test serves that directory on loopback under a fresh Chromium profile, blocks public DNS and intercepts both worker transports. It checks a rejected then repaired call, a failed provider call after a tentative edit with full rollback, the absence of transcripts and native tools, the active candidate IDs, reset, export and clear-key behavior. It uses 17 mock requests and requires neither payment nor credentials. It does not test live provider account permissions, browser cross-origin restrictions or actual model quality. The script accepts the existing `CHROMIUM_FLAGS` environment override for the local test harness.

For new model releases, `experiments/compare/release.py` and `experiments/compare/package_selected.py` also stage the three API engine modules alongside the shared UI. The UI-only installer derives its own cache stamp from the current release manifests and source files. Run it again after changing the engine or UI before publishing a text-only update.
