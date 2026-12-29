// Colours come from the Home Assistant theme.
export const STYLE = `
:host{display:block;height:100%;overflow:hidden;--bg:var(--primary-background-color,#f5f5f5);--card:var(--card-background-color,#fff);--fg:var(--primary-text-color,#222);--line:var(--divider-color,#ddd);--acc:var(--primary-color,#0079a5);--onacc:var(--text-primary-color,#fff);--head:var(--app-header-background-color,var(--acc));--headfg:var(--app-header-text-color,#fff);--muted:color-mix(in srgb,var(--fg) 72%,var(--card));--soft:color-mix(in srgb,var(--acc) 14%,var(--card));--ok:color-mix(in srgb,var(--success-color,#43a047) 78%,var(--fg));--oks:color-mix(in srgb,var(--success-color,#43a047) 18%,var(--card));--warn:color-mix(in srgb,#e07800 78%,var(--fg));--err:var(--error-color,#db4437);--errs:color-mix(in srgb,var(--err) 14%,var(--card));color:var(--fg);background:var(--bg);font:16px/1.35 Roboto,system-ui,sans-serif;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-tap-highlight-color:transparent}
*{box-sizing:border-box;min-width:0}
button,input,select,textarea{font:inherit;color:inherit}
button{cursor:pointer;touch-action:manipulation}
button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid var(--acc);outline-offset:1px}
svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none}
#app{height:100%;display:flex;flex-direction:column}
header{display:flex;align-items:center;gap:8px;height:56px;padding:0 12px;background:var(--head);color:var(--headfg);flex:none}
header h1{font-size:19px;font-weight:400;margin:0 12px 0 4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
header .ib{background:none;border:0;color:inherit;width:44px;height:44px;display:grid;place-items:center;flex:none}
nav{display:flex;height:100%;overflow-x:auto;scrollbar-width:none}
nav button{background:none;border:0;border-bottom:3px solid transparent;color:inherit;opacity:.8;padding:3px 14px 0;white-space:nowrap}
nav button.on{opacity:1;border-color:currentColor;font-weight:500}
.bar{display:flex;align-items:center;gap:12px;padding:10px 14px;background:var(--err);color:#fff;font-weight:500;flex:none}
.bar.i{background:var(--soft);color:var(--fg)}
main{flex:1;min-height:0;overflow:auto;padding:12px}
main.o{display:grid;grid-template-columns:minmax(0,1fr) 348px;grid-template-rows:minmax(0,1fr);gap:12px;overflow:hidden}
.l{display:flex;flex-direction:column;gap:10px;min-height:0}
.cats{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(max-content,1fr);gap:8px;overflow-x:auto;scrollbar-width:none;flex:none}
.cats button{height:54px;padding:0 10px;border:1px solid var(--line);border-radius:12px;background:var(--card);font-weight:500;white-space:nowrap}
.cats button.on{background:var(--acc);border-color:var(--acc);color:var(--onacc)}
.cats i{font-style:normal;margin-left:7px;padding:1px 8px;border-radius:10px;background:var(--soft);color:var(--fg);font-size:14px}
.tiles{flex:1;overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(145px,1fr));grid-auto-rows:minmax(80px,max-content);gap:8px;align-content:start}
.t{position:relative;border:2px solid var(--line);border-radius:12px;background:var(--card);padding:8px 10px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;font-size:17px;font-weight:500;line-height:1.2;overflow-wrap:anywhere;hyphens:auto}
.t:active{background:var(--soft)}
.t.on{border-color:var(--acc);background:var(--soft);padding-right:40px;padding-left:40px}
.t em{position:absolute;top:6px;right:6px;min-width:30px;height:30px;padding:0 6px;border-radius:15px;background:var(--acc);color:var(--onacc);font-style:normal;font-weight:700;line-height:30px}
.t small{font-size:14px;font-weight:400;color:var(--warn);margin-top:3px}
.r{display:flex;flex-direction:column;gap:12px;overflow:auto;overscroll-behavior:contain}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;flex:none}
.cart{border:2px solid var(--acc)}
.sticky{position:sticky;bottom:0;background:var(--card);padding-top:8px}
h2{font-size:18px;font-weight:600;margin:0;display:flex;align-items:baseline;gap:8px}h2 span{font-size:15px;font-weight:400;color:var(--muted)}
p{margin:6px 0}.mut{color:var(--muted)}
.row{display:flex;align-items:center;gap:8px}.g{flex:1}
.ln{display:flex;align-items:center;gap:4px;border-top:1px solid var(--line);padding:4px 0}
.ln .g{overflow-wrap:anywhere}.ln:first-of-type{border-top:0}
.sq{width:46px;height:46px;border:1px solid var(--line);background:var(--card);border-radius:10px;display:grid;place-items:center;flex:none;font-weight:600}
.n{width:34px;text-align:center;font-weight:700;font-size:18px;flex:none}
.ck{flex:1;display:flex;align-items:center;gap:10px;min-height:48px;background:none;border:0;padding:4px 2px;text-align:left;font-size:17px;overflow-wrap:anywhere}
.ck u{width:30px;height:30px;border:2px solid var(--muted);border-radius:8px;display:grid;place-items:center;flex:none;color:transparent;text-decoration:none}
.ck.ok u{background:var(--ok);border-color:var(--ok);color:var(--card)}.ck.ok span{color:var(--muted)}
.ck small{display:block;font-size:14px;color:var(--warn)}
.b{min-height:50px;padding:0 14px;border:1px solid var(--line);background:var(--card);border-radius:10px;display:inline-flex;align-items:center;justify-content:center;gap:8px;font-weight:500;flex:1}
.b.p{background:var(--acc);border-color:var(--acc);color:var(--onacc);font-weight:600}
.b.ok{background:var(--ok);border-color:var(--ok);color:var(--card);font-weight:600}
.b:disabled{opacity:.45;cursor:default}
.act{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.act .w{flex-basis:100%}
.st{display:flex;align-items:center;gap:6px;font-size:14px;color:var(--muted);margin:4px 0}.st svg{width:18px;height:18px}
.st.error{background:var(--errs);color:var(--fg);border-radius:10px;padding:8px 10px;font-size:15px}.st.error svg{color:var(--err);width:24px;height:24px}.st.error .b{min-height:46px;flex:none}
input,select,textarea{font-size:16px;min-height:46px;padding:0 10px;border:1px solid var(--line);border-radius:10px;background:var(--card);width:100%;-webkit-user-select:text;user-select:text}
input[type=checkbox]{width:28px;height:28px;min-height:0;flex:none;margin:0;accent-color:var(--acc)}
textarea{padding:10px;height:46vh;line-height:1.5;resize:vertical}
label{display:block;margin:12px 0 4px;font-weight:500}
.se{max-width:720px;margin:0 auto;display:flex;flex-direction:column;gap:12px}
.miss{color:var(--err);font-weight:500}
#to{position:absolute;left:50%;bottom:20px;transform:translateX(-50%);z-index:9;max-width:92%}
#to:not(:empty){background:#323232;color:#fff;border-radius:10px;padding:8px 8px 8px 18px;display:flex;gap:12px;align-items:center;min-height:52px;box-shadow:0 4px 16px #0005}
#to button{background:none;border:0;color:#9fd8ff;font-weight:600;min-height:44px;padding:0 12px}
@media(max-width:900px){main.o{grid-template-columns:minmax(0,1fr) 290px}}
@media(max-width:700px){main.o{display:block;overflow:auto}.tiles{overflow:visible;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));margin-bottom:12px}.r{overflow:visible}header h1{display:none}nav button{padding:3px 9px 0}}
`;
