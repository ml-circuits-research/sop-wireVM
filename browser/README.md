# Browser integration

The scene, SVG renderer, typed controls and learned policies run in the browser.<br>
The [controls test](../experiments/editor/controls.mjs) checks emitted circuits against the schemas.<br>
The static [nlu-demo](https://github.com/ml-circuits-research/nlu-demo) host loads just the selected model.

After changing a module, run `npm test` here and `node scripts/build.mjs` in the sibling nlu-demo checkout. Serve its docs directory. Use the [editor guide](../experiments/editor/README.md) for distribution and parity checks. Keep experimental clients in [history](../archive/README.md).
