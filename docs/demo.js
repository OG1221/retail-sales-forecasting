"use strict";

const weekSelect = document.getElementById("week");
const summary = document.getElementById("summary");
const canvas = document.getElementById("chart");
const table = document.getElementById("values");
const number = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 2 });
const shortDate = (date) => date.slice(5).split("-").reverse().join(".");
const error = (days, key) =>
    days.reduce((sum, day) => sum + Math.abs(day[key] - day.actual), 0) / days.length;

for (const [index, days] of weeks.entries()) {
    const option = document.createElement("option");
    const worstWeek = index === 1 ? " (максимальная MAE Ridge)" : "";
    option.value = index;
    option.textContent = shortDate(days[0].date) + " – " + shortDate(days.at(-1).date) + worstWeek;
    weekSelect.append(option);
}

function draw(days) {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    const ctx = canvas.getContext("2d");
    if (!ctx || width < 100) return;
    ctx.scale(ratio, ratio);
    ctx.font = "12px system-ui";
    const series = [
        { key: "seasonal_naive", color: "#a45214", dash: [6, 4] },
        { key: "ridge", color: "#2457bd", dash: [] },
        { key: "actual", color: "#17233c", dash: [] },
    ];
    const points = days.flatMap(day => series.map(({ key }) => day[key]));
    const low = Math.floor(Math.min(...points) / 500) * 500;
    const high = Math.ceil(Math.max(...points) / 500) * 500;
    const x = index => 53 + index * (width - 72) / (days.length - 1);
    const y = value => height - 33 - (value - low) * (height - 49) / Math.max(high - low, 1);

    ctx.textAlign = "right";
    for (let tick = low; tick <= high; tick += 500) {
        ctx.fillStyle = "#52637d";
        ctx.fillText(number.format(tick), 45, y(tick) + 4);
        ctx.strokeStyle = "#e3eaf3";
        ctx.beginPath();
        ctx.moveTo(53, y(tick));
        ctx.lineTo(width - 18, y(tick));
        ctx.stroke();
    }

    ctx.textAlign = "center";
    days.forEach((day, index) => ctx.fillText(shortDate(day.date), x(index), height - 11));
    for (const { key, color, dash } of series) {
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.5;
        ctx.setLineDash(dash);
        ctx.beginPath();
        days.forEach((day, index) => {
            if (index === 0) ctx.moveTo(x(index), y(day[key]));
            else ctx.lineTo(x(index), y(day[key]));
        });
        ctx.stroke();
    }
}

function render() {
    const days = weeks[Number(weekSelect.value)];
    summary.textContent = "MAE за неделю · Ridge " + number.format(error(days, "ridge"))
        + " · Неделя назад " + number.format(error(days, "seasonal_naive"));
    table.replaceChildren(...days.map(day => {
        const row = document.createElement("tr");
        const date = document.createElement("th");
        date.scope = "row";
        date.textContent = shortDate(day.date);
        row.append(date);
        for (const key of ["actual", "ridge", "seasonal_naive"]) {
            row.insertCell().textContent = number.format(day[key]);
        }
        return row;
    }));
    draw(days);
}

weekSelect.addEventListener("change", render);
window.addEventListener("resize", render);
render();
