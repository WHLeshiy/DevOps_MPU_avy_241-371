const API_BASE = "";

let currentUser = null;
let currentToken = localStorage.getItem("access_token");
let allLots = [];
let currentFilter = "ALL";
let currentCategory = "ALL";

document.addEventListener("DOMContentLoaded", () => {
    checkHealth();
    if (currentToken) {
        fetchCurrentUser();
    }
    loadLots();
    setInterval(updateTimers, 1000);
});

// Toast Notifications
function showToast(message, type = "success") {
    const container = document.getElementById("toast-container");
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.innerText = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
}

// Health Check
async function checkHealth() {
    try {
        const res = await fetch(`${API_BASE}/health`);
        const data = await res.json();
        const badge = document.getElementById("system-status-badge");
        if (res.ok && data.status === "ok") {
            badge.innerText = "ONLINE";
            badge.style.color = "#ffffff";
        } else {
            badge.innerText = "OFFLINE";
            badge.style.color = "#c93b3b";
        }
    } catch (e) {
        const badge = document.getElementById("system-status-badge");
        badge.innerText = "OFFLINE";
        badge.style.color = "#c93b3b";
    }
}

// User Authentication
async function fetchCurrentUser() {
    try {
        const res = await fetch(`${API_BASE}/api/auth/me`, {
            headers: { "Authorization": `Bearer ${currentToken}` }
        });
        if (res.ok) {
            currentUser = await res.json();
            updateUIAuth();
        } else {
            logout();
        }
    } catch (e) {
        logout();
    }
}

function updateUIAuth() {
    const authButtons = document.getElementById("auth-buttons");
    const userProfile = document.getElementById("user-profile");
    const userName = document.getElementById("user-name");
    const userRoleBadge = document.getElementById("user-role-badge");
    const createLotBtn = document.getElementById("create-lot-nav-btn");

    if (currentUser) {
        authButtons.style.display = "none";
        userProfile.style.display = "flex";
        userName.innerText = currentUser.full_name;
        userRoleBadge.innerText = currentUser.role === "seller" ? "Продавец" : "Покупатель";
        createLotBtn.style.display = currentUser.role === "seller" ? "inline-block" : "none";
    } else {
        authButtons.style.display = "flex";
        userProfile.style.display = "none";
        createLotBtn.style.display = "none";
    }
}

async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById("login-email").value;
    const password = document.getElementById("login-password").value;

    try {
        const res = await fetch(`${API_BASE}/api/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Ошибка авторизации");

        currentToken = data.access_token;
        localStorage.setItem("access_token", currentToken);
        currentUser = data.user;
        updateUIAuth();
        closeModal("login-modal");
        showToast(`Добро пожаловать, ${currentUser.full_name}!`);
        loadLots();
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const full_name = document.getElementById("reg-name").value;
    const email = document.getElementById("reg-email").value;
    const password = document.getElementById("reg-password").value;
    const role = document.getElementById("reg-role").value;

    try {
        const res = await fetch(`${API_BASE}/api/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ full_name, email, password, role })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Ошибка регистрации");

        showToast("Регистрация успешна! Войдите в свой аккаунт.");
        closeModal("register-modal");
        openModal("login-modal");
    } catch (err) {
        showToast(err.message, "error");
    }
}

function logout() {
    currentUser = null;
    currentToken = null;
    localStorage.removeItem("access_token");
    updateUIAuth();
    showToast("Вы успешно вышли из системы");
    loadLots();
}

// Navigation Tabs
function switchTab(tabId) {
    document.querySelectorAll(".nav-btn").forEach(btn => btn.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(tab => tab.style.display = "none");

    if (tabId === "active-lots") {
        document.getElementById("tab-active-lots").style.display = "block";
        event.target.classList.add("active");
        loadLots();
    } else if (tabId === "sales-history") {
        document.getElementById("tab-sales-history").style.display = "block";
        event.target.classList.add("active");
        loadSalesReport();
    }
}

// Modal Handlers
function openModal(id) { document.getElementById(id).classList.add("active"); }
function closeModal(id) { document.getElementById(id).classList.remove("active"); }

function openCreateLotModal() {
    if (!currentUser || currentUser.role !== "seller") {
        showToast("Только пользователи с ролью 'Продавец' могут выставлять лоты", "error");
        return;
    }
    openModal("create-lot-modal");
}

// Lots Management
async function loadLots() {
    try {
        const res = await fetch(`${API_BASE}/api/lots`);
        allLots = await res.json();
        document.getElementById("total-lots-count").innerText = allLots.filter(l => l.status === "ACTIVE").length;
        renderLots();
    } catch (e) {
        showToast("Не удалось загрузить лоты", "error");
    }
}

function filterLots(status) {
    currentFilter = status;
    document.querySelectorAll(".filter-btn").forEach(btn => btn.classList.remove("active"));
    event.target.classList.add("active");
    renderLots();
}

function filterCategory(value) {
    currentCategory = value;
    renderLots();
}

function renderLots() {
    const grid = document.getElementById("lots-grid");
    grid.innerHTML = "";

    const filtered = allLots.filter(lot => {
        const statusMatch = currentFilter === "ALL" || lot.status === currentFilter;
        const categoryMatch = currentCategory === "ALL" || lot.category === currentCategory;
        return statusMatch && categoryMatch;
    });

    if (filtered.length === 0) {
        grid.innerHTML = `<div style="grid-column: 1/-1; text-align: center; color: var(--text-secondary); padding: 3rem;">Лоты по данному фильтру не найдены.</div>`;
        return;
    }

    filtered.forEach(lot => {
        const isCompleted = lot.status === "COMPLETED";
        const card = document.createElement("div");
        card.className = "glass-card lot-card";
        
        card.innerHTML = `
            <div>
                <div class="lot-header">
                    <h3 class="lot-title">${escapeHtml(lot.title)}</h3>
                    <span class="lot-status ${isCompleted ? 'status-completed' : 'status-active'}">
                        ${isCompleted ? 'ЗАВЕРШЕН' : 'В ТОРГАХ'}
                    </span>
                </div>
                <p class="lot-description">Категория: ${escapeHtml(lot.category || 'other')}</p>
                <p class="lot-description">${escapeHtml(lot.description || 'Описание не указано')}</p>
            </div>
            <div>
                <div class="price-box">
                    <div>
                        <div class="price-label">Текущая цена</div>
                        <div class="price-value">${lot.current_price.toLocaleString()} ₽</div>
                    </div>
                    <div style="text-align: right;">
                        <div class="price-label">Ставки</div>
                        <div style="font-weight: 600; color: #fff;">${lot.bids.length}</div>
                    </div>
                </div>
                <div class="lot-footer">
                    <div>Продавец: <b>${escapeHtml(lot.seller_name || 'Неизвестен')}</b></div>
                    <div class="timer-display" data-endtime="${lot.end_time}">--:--:--</div>
                </div>
                ${!isCompleted ? `
                    <button class="btn btn-primary btn-full" style="margin-top: 1rem;" onclick="openBidModal(${lot.id})">
                        ⚡ Сделать ставку
                    </button>
                ` : ''}
            </div>
        `;
        grid.appendChild(card);
    });

    updateTimers();
}

function updateTimers() {
    document.querySelectorAll(".timer-display").forEach(el => {
        const end = new Date(el.dataset.endtime).getTime();
        const now = new Date().getTime();
        const diff = end - now;

        if (diff <= 0) {
            el.innerText = "Аукцион завершен";
            el.style.color = "var(--accent-red)";
        } else {
            const h = Math.floor(diff / (1000 * 60 * 60));
            const m = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
            const s = Math.floor((diff % (1000 * 60)) / 1000);
            el.innerText = `⏳ ${h}ч ${m}м ${s}с`;
            el.style.color = "var(--accent-cyan)";
        }
    });
}

// Bidding Logic
function openBidModal(lotId) {
    if (!currentUser) {
        showToast("Сначала войдите в аккаунт, чтобы делать ставки", "error");
        openModal("login-modal");
        return;
    }

    const lot = allLots.find(l => l.id === lotId);
    if (!lot) return;

    // Client-side quick check
    if (currentUser.id === lot.seller_id) {
        showToast("Продавец не может делать ставки на собственный лот!", "error");
        return;
    }

    const minReq = lot.current_price + lot.min_bid_increment;
    document.getElementById("bid-lot-id").value = lot.id;
    document.getElementById("bid-modal-lot-info").innerHTML = `
        <p>Лот: <b>${escapeHtml(lot.title)}</b></p>
        <p>Текущая цена: <b>${lot.current_price} ₽</b> | Шаг: <b>+${lot.min_bid_increment} ₽</b></p>
    `;
    document.getElementById("bid-amount").value = minReq;
    document.getElementById("bid-amount").min = minReq;
    document.getElementById("bid-min-hint").innerText = `Минимальная допустимая ставка: ${minReq} ₽`;

    openModal("bid-modal");
}

async function handlePlaceBid(e) {
    e.preventDefault();
    const lotId = document.getElementById("bid-lot-id").value;
    const amount = parseFloat(document.getElementById("bid-amount").value);

    try {
        const res = await fetch(`${API_BASE}/api/lots/${lotId}/bids`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${currentToken}`
            },
            body: JSON.stringify({ amount })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Не удалось сделать ставку");

        showToast("Ставка успешно принята!");
        closeModal("bid-modal");
        loadLots();
    } catch (err) {
        showToast(err.message, "error");
    }
}

// Lot Creation Logic
async function handleCreateLot(e) {
    e.preventDefault();
    const title = document.getElementById("lot-title").value;
    const description = document.getElementById("lot-description").value;
    const starting_price = parseFloat(document.getElementById("lot-start-price").value);
    const min_bid_increment = parseFloat(document.getElementById("lot-increment").value);
    const duration_hours = parseInt(document.getElementById("lot-duration").value);
    const category = document.getElementById("lot-category").value;

    try {
        const res = await fetch(`${API_BASE}/api/lots`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${currentToken}`
            },
            body: JSON.stringify({ title, description, starting_price, min_bid_increment, duration_hours, category })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Не удалось создать лот");

        showToast("Лот успешно опубликован на аукционе!");
        closeModal("create-lot-modal");
        document.getElementById("create-lot-form").reset();
        loadLots();
    } catch (err) {
        showToast(err.message, "error");
    }
}

// Sales Report Tab
async function loadSalesReport() {
    const tbody = document.getElementById("sales-table-body");
    try {
        const res = await fetch(`${API_BASE}/api/reports/sales`);
        const sales = await res.json();
        tbody.innerHTML = "";

        if (sales.length === 0) {
            tbody.innerHTML = `<tr><td colspan="5" style="text-align:center;">Сделки пока отсутствуют.</td></tr>`;
            return;
        }

        sales.forEach(sale => {
            const tr = document.createElement("tr");
            tr.innerHTML = `
                <td>#${sale.id}</td>
                <td>Лот #${sale.lot_id}</td>
                <td>Покупатель #${sale.buyer_id}</td>
                <td style="color: var(--accent-green); font-weight:700;">${sale.final_price.toLocaleString()} ₽</td>
                <td>${new Date(sale.closed_at).toLocaleString()}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color: var(--accent-red);">Ошибка загрузки отчета.</td></tr>`;
    }
}

function escapeHtml(str) {
    return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
