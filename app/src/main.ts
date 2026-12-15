import { createApp } from "vue";
import { createPinia } from "pinia";
import App from "./components/App.vue";
import "@fontsource/source-serif-4/400.css";
import "@fontsource/source-serif-4/600.css";
import "@fontsource/source-serif-4/700.css";
import "@fontsource/literata/600.css";
import "@fontsource/literata/800.css";
import "./style.css";
import { watchErrors } from "./guided/report";

watchErrors();

createApp(App).use(createPinia()).mount("#app");

// disable the right click menu
document.addEventListener("contextmenu", (e) => e.preventDefault());
