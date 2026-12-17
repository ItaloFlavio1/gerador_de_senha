(function () {
  "use strict";

  const APP = window.__APP_DATA__ || {};
  const STORE = APP.store || {};
  const CATEGORIES = APP.categories || [];
  const URLS = APP.urls || {};

  const STORAGE_KEYS = {
    CART: "imports_cm_utilidades_cart_v1",
    THEME: "catalogo_flask_theme_v1",
    CUSTOMER: "catalogo_flask_customer_v1"
  };

  const state = {
    products: APP.products || [],
    activeCategory: "all",
    searchQuery: "",
    cart: loadJson(STORAGE_KEYS.CART, []),
    activeProduct: null,
    modalOption: "",
    modalQty: 1,
    deliveryMethod: (STORE.delivery_options && STORE.delivery_options[0]?.id) || "entrega",
    paymentMethod: (STORE.payment_methods && STORE.payment_methods[0]) || "Pix",
    toastTimer: null,
    searchDebounce: null
  };

  const el = {
    themeToggleBtn: document.getElementById("themeToggleBtn"),
    openCartHeaderBtn: document.getElementById("openCartHeaderBtn"),
    headerCartCount: document.getElementById("headerCartCount"),

    searchInput: document.getElementById("searchInput"),
    clearSearchBtn: document.getElementById("clearSearchBtn"),
    categoryBar: document.getElementById("categoryBar"),
    activeCategoryTitle: document.getElementById("activeCategoryTitle"),
    resultCount: document.getElementById("resultCount"),
    resetFilterBtn: document.getElementById("resetFilterBtn"),
    productsGrid: document.getElementById("productsGrid"),
    emptyState: document.getElementById("emptyState"),
    emptyResetBtn: document.getElementById("emptyResetBtn"),

    floatingCartBar: document.getElementById("floatingCartBar"),
    floatingCartCount: document.getElementById("floatingCartCount"),
    floatingCartTotal: document.getElementById("floatingCartTotal"),
    openCartFloatingBtn: document.getElementById("openCartFloatingBtn"),

    productModalBackdrop: document.getElementById("productModalBackdrop"),
    modalBackBtn: document.getElementById("modalBackBtn"),
    modalCloseBtn: document.getElementById("modalCloseBtn"),
    copyProductLinkBtn: document.getElementById("copyProductLinkBtn"),
    modalProductImage: document.getElementById("modalProductImage"),
    modalProductBadge: document.getElementById("modalProductBadge"),
    modalProductPuffs: document.getElementById("modalProductPuffs"),
    modalProductTitle: document.getElementById("modalProductTitle"),
    modalProductDesc: document.getElementById("modalProductDesc"),
    modalProductPrice: document.getElementById("modalProductPrice"),
    modalProductOldPrice: document.getElementById("modalProductOldPrice"),
    modalOptionsSection: document.getElementById("modalOptionsSection"),
    modalOptionLabel: document.getElementById("modalOptionLabel"),
    modalSelectedOptionHint: document.getElementById("modalSelectedOptionHint"),
    modalOptionsList: document.getElementById("modalOptionsList"),
    modalQtyMinus: document.getElementById("modalQtyMinus"),
    modalQtyPlus: document.getElementById("modalQtyPlus"),
    modalQtyValue: document.getElementById("modalQtyValue"),
    modalLineTotal: document.getElementById("modalLineTotal"),
    quickDeliverySelect: document.getElementById("quickDeliverySelect"),
    quickPaymentSelect: document.getElementById("quickPaymentSelect"),
    modalNoteInput: document.getElementById("modalNoteInput"),
    addToCartFromModalBtn: document.getElementById("addToCartFromModalBtn"),
    directWhatsappOrderBtn: document.getElementById("directWhatsappOrderBtn"),

    cartDrawerBackdrop: document.getElementById("cartDrawerBackdrop"),
    cartBackBtn: document.getElementById("cartBackBtn"),
    cartCloseBtn: document.getElementById("cartCloseBtn"),
    clearCartBtn: document.getElementById("clearCartBtn"),
    cartItemsContainer: document.getElementById("cartItemsContainer"),
    cartEmptyState: document.getElementById("cartEmptyState"),
    cartEmptyBackBtn: document.getElementById("cartEmptyBackBtn"),
    cartCheckoutForm: document.getElementById("cartCheckoutForm"),
    cartDeliveryPills: document.getElementById("cartDeliveryPills"),
    cartAddressGroup: document.getElementById("cartAddressGroup"),
    customerAddressInput: document.getElementById("customerAddressInput"),
    customerNameInput: document.getElementById("customerNameInput"),
    cartPaymentPills: document.getElementById("cartPaymentPills"),
    cartNotesInput: document.getElementById("cartNotesInput"),
    cartDrawerFooter: document.getElementById("cartDrawerFooter"),
    cartTotalAmount: document.getElementById("cartTotalAmount"),
    checkoutWhatsappBtn: document.getElementById("checkoutWhatsappBtn"),
    copyOrderTextBtn: document.getElementById("copyOrderTextBtn"),

    toast: document.getElementById("toast")
  };

  function loadJson(key, fallback) {
    try {
      const raw = localStorage.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch {
      return fallback;
    }
  }

  function saveJson(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      // Ignora erro de armazenamento em modo privado
    }
  }

  function formatCurrency(value) {
    const num = Number(value) || 0;
    const currency = STORE.currency || "R$";
    return `${currency} ${num.toFixed(2).replace(".", ",")}`;
  }

  function showToast(message) {
    el.toast.textContent = message;
    el.toast.classList.remove("hidden");
    clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => {
      el.toast.classList.add("hidden");
    }, 2600);
  }

  function initTheme() {
    const saved = localStorage.getItem(STORAGE_KEYS.THEME);
    if (saved === "dark" || saved === "light") {
      document.documentElement.setAttribute("data-theme", saved);
    }
    el.themeToggleBtn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme");
      const next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem(STORAGE_KEYS.THEME, next);
      } catch {
        // Ignora
      }
    });
  }

  function initCheckoutOptions() {
    el.quickDeliverySelect.replaceChildren();
    (STORE.delivery_options || []).forEach((opt) => {
      const optionEl = document.createElement("option");
      optionEl.value = opt.id;
      optionEl.textContent = opt.label;
      el.quickDeliverySelect.appendChild(optionEl);
    });

    el.quickPaymentSelect.replaceChildren();
    (STORE.payment_methods || []).forEach((method) => {
      const optionEl = document.createElement("option");
      optionEl.value = method;
      optionEl.textContent = method;
      el.quickPaymentSelect.appendChild(optionEl);
    });

    const savedCustomer = loadJson(STORAGE_KEYS.CUSTOMER, {});
    if (savedCustomer.name) el.customerNameInput.value = savedCustomer.name;
    if (savedCustomer.address) el.customerAddressInput.value = savedCustomer.address;

    renderCartOptionPills();
  }

  function renderCartOptionPills() {
    el.cartDeliveryPills.replaceChildren();
    (STORE.delivery_options || []).forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `option-pill${state.deliveryMethod === opt.id ? " selected" : ""}`;
      btn.textContent = opt.label;
      btn.addEventListener("click", () => {
        state.deliveryMethod = opt.id;
        renderCartOptionPills();
        updateAddressVisibility();
      });
      el.cartDeliveryPills.appendChild(btn);
    });

    el.cartPaymentPills.replaceChildren();
    (STORE.payment_methods || []).forEach((method) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `option-pill${state.paymentMethod === method ? " selected" : ""}`;
      btn.textContent = method;
      btn.addEventListener("click", () => {
        state.paymentMethod = method;
        renderCartOptionPills();
      });
      el.cartPaymentPills.appendChild(btn);
    });

    updateAddressVisibility();
  }

  function updateAddressVisibility() {
    const isDelivery = state.deliveryMethod === "entrega";
    el.cartAddressGroup.classList.toggle("hidden", !isDelivery);
  }

  async function fetchFilteredProducts() {
    const params = new URLSearchParams();
    if (state.activeCategory !== "all") params.set("categoria", state.activeCategory);
    if (state.searchQuery.trim()) params.set("q", state.searchQuery.trim());

    const queryStr = params.toString();
    const url = queryStr ? `${URLS.apiProducts}?${queryStr}` : URLS.apiProducts;

    try {
      const res = await fetch(url);
      const data = await res.json();
      if (data.ok) {
        state.products = data.products;
        renderProductsGrid();
      }
    } catch {
      showToast("Erro ao atualizar catálogo.");
    }
  }

  function updateCategoryButtons() {
    el.categoryBar.querySelectorAll(".category-chip").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.category === state.activeCategory);
    });
  }

  function resetCatalogFilters() {
    state.activeCategory = "all";
    state.searchQuery = "";
    el.searchInput.value = "";
    el.clearSearchBtn.classList.add("hidden");
    updateCategoryButtons();
    fetchFilteredProducts();
  }

  function renderProductsGrid() {
    const list = state.products;
    const activeCatObj = CATEGORIES.find((c) => c.id === state.activeCategory);
    const isFiltered = state.activeCategory !== "all" || state.searchQuery.trim().length > 0;

    el.activeCategoryTitle.textContent = state.searchQuery.trim()
      ? `Resultados para "${state.searchQuery.trim()}"`
      : activeCatObj?.name || "Todos os produtos";

    el.resultCount.textContent = `${list.length} ${list.length === 1 ? "produto" : "produtos"}`;
    el.resetFilterBtn.classList.toggle("hidden", !isFiltered);

    el.productsGrid.replaceChildren();
    el.emptyState.classList.toggle("hidden", list.length > 0);

    list.forEach((product) => {
      const card = document.createElement("article");
      card.className = "product-card";
      card.dataset.productId = product.id;
      card.tabIndex = 0;
      card.setAttribute("role", "button");
      card.setAttribute("aria-label", `Abrir opções de ${product.name}`);

      const media = document.createElement("div");
      media.className = "product-media";

      const img = document.createElement("img");
      img.src = product.image;
      img.alt = product.name;
      img.loading = "lazy";
      media.appendChild(img);

      if (product.badge) {
        const badge = document.createElement("span");
        badge.className = "product-badge";
        badge.textContent = product.badge;
        media.appendChild(badge);
      }

      if (product.puffs) {
        const puffs = document.createElement("span");
        puffs.className = "puffs-tag";
        puffs.textContent = product.puffs;
        media.appendChild(puffs);
      }

      const body = document.createElement("div");
      body.className = "product-body";

      const title = document.createElement("h3");
      title.className = "product-title";
      title.textContent = product.name;

      const desc = document.createElement("p");
      desc.className = "product-desc";
      desc.textContent = product.short_desc;

      body.appendChild(title);
      body.appendChild(desc);

      if (product.options && product.options.length > 0) {
        const flavorRow = document.createElement("div");
        flavorRow.className = "flavor-preview-row";
        product.options.slice(0, 3).forEach((opt) => {
          const chip = document.createElement("span");
          chip.className = "flavor-mini-chip";
          chip.textContent = opt.name;
          flavorRow.appendChild(chip);
        });
        if (product.options.length > 3) {
          const more = document.createElement("span");
          more.className = "flavor-mini-chip more";
          more.textContent = `+${product.options.length - 3} opções`;
          flavorRow.appendChild(more);
        }
        body.appendChild(flavorRow);
      }

      const footer = document.createElement("div");
      footer.className = "product-footer";

      const priceWrap = document.createElement("div");
      priceWrap.className = "price-wrap";

      if (product.old_price) {
        const oldP = document.createElement("span");
        oldP.className = "old-price";
        oldP.textContent = formatCurrency(product.old_price);
        priceWrap.appendChild(oldP);
      }

      const currP = document.createElement("span");
      currP.className = "current-price";
      currP.textContent = formatCurrency(product.price);
      priceWrap.appendChild(currP);
      const priceCaption = document.createElement("span");
      priceCaption.className = "price-caption";
      priceCaption.textContent = "por unidade";
      priceWrap.appendChild(priceCaption);

      const link = document.createElement("a");
      link.href = `/produto/${encodeURIComponent(product.id)}`;
      link.className = "card-order-link";
      link.dataset.openProduct = product.id;
      link.textContent = product.in_stock ? "Ver produto" : "Indisponível";

      footer.appendChild(priceWrap);
      footer.appendChild(link);
      body.appendChild(footer);

      card.appendChild(media);
      card.appendChild(body);
      el.productsGrid.appendChild(card);
    });
  }

  function openProductModal(product, pushRoute = true) {
    state.activeProduct = product;
    state.modalQty = 1;
    const firstAvailable = (product.options || []).find((o) => o.available !== false);
    state.modalOption = firstAvailable ? firstAvailable.name : "";
    const unavailable = !product.in_stock || ((product.options || []).length > 0 && !firstAvailable);
    el.addToCartFromModalBtn.disabled = unavailable;
    el.directWhatsappOrderBtn.disabled = unavailable;

    el.modalProductImage.src = product.image;
    el.modalProductImage.alt = product.name;
    el.modalProductTitle.textContent = product.name;
    el.modalProductDesc.textContent = product.full_desc || product.short_desc;
    el.modalProductPrice.textContent = formatCurrency(product.price);

    el.modalProductBadge.textContent = product.badge || "";
    el.modalProductBadge.classList.toggle("hidden", !product.badge);

    el.modalProductPuffs.textContent = product.puffs || "";
    el.modalProductPuffs.classList.toggle("hidden", !product.puffs);

    if (product.old_price) {
      el.modalProductOldPrice.textContent = formatCurrency(product.old_price);
      el.modalProductOldPrice.classList.remove("hidden");
    } else {
      el.modalProductOldPrice.classList.add("hidden");
    }

    el.modalNoteInput.value = "";
    el.quickDeliverySelect.value = state.deliveryMethod;
    el.quickPaymentSelect.value = state.paymentMethod;

    renderModalOptions();
    updateModalQtyUI();

    el.productModalBackdrop.classList.remove("hidden");
    document.body.classList.add("modal-open");

    if (pushRoute) {
      const targetPath = `/produto/${encodeURIComponent(product.id)}`;
      if (window.location.pathname !== targetPath) {
        history.pushState({ productId: product.id }, "", targetPath);
      }
    }
  }

  function closeProductModal(updateHistory = true) {
    el.productModalBackdrop.classList.add("hidden");
    state.activeProduct = null;
    if (el.cartDrawerBackdrop.classList.contains("hidden")) {
      document.body.classList.remove("modal-open");
    }
    if (updateHistory && window.location.pathname.startsWith("/produto/")) {
      history.pushState({}, "", URLS.index || "/");
    }
  }

  function renderModalOptions() {
    const product = state.activeProduct;
    if (!product || !product.options || product.options.length === 0) {
      el.modalOptionsSection.classList.add("hidden");
      return;
    }

    el.modalOptionsSection.classList.remove("hidden");
    el.modalOptionLabel.textContent = product.option_label || "Escolha uma opção";
    el.modalSelectedOptionHint.textContent = state.modalOption ? `Selecionado: ${state.modalOption}` : "";

    el.modalOptionsList.replaceChildren();
    product.options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `option-pill${state.modalOption === opt.name ? " selected" : ""}`;
      btn.textContent = opt.name;
      btn.disabled = opt.available === false;
      btn.addEventListener("click", () => {
        state.modalOption = opt.name;
        renderModalOptions();
      });
      el.modalOptionsList.appendChild(btn);
    });
  }

  function updateModalQtyUI() {
    el.modalQtyValue.textContent = String(state.modalQty);
    const unitPrice = state.activeProduct ? state.activeProduct.price : 0;
    el.modalLineTotal.textContent = `Total: ${formatCurrency(unitPrice * state.modalQty)}`;
  }

  function syncCartUI() {
    saveJson(STORAGE_KEYS.CART, state.cart);
    const totalQty = state.cart.reduce((sum, item) => sum + item.qty, 0);
    const totalAmount = state.cart.reduce((sum, item) => sum + item.price * item.qty, 0);

    el.headerCartCount.textContent = String(totalQty);
    el.floatingCartCount.textContent = `${totalQty} ${totalQty === 1 ? "item" : "itens"}`;
    el.floatingCartTotal.textContent = formatCurrency(totalAmount);
    el.cartTotalAmount.textContent = formatCurrency(totalAmount);

    el.floatingCartBar.classList.toggle("hidden", totalQty === 0);
    el.clearCartBtn.classList.toggle("hidden", totalQty === 0);
    el.cartEmptyState.classList.toggle("hidden", totalQty > 0);
    el.cartCheckoutForm.classList.toggle("hidden", totalQty === 0);
    el.cartDrawerFooter.classList.toggle("hidden", totalQty === 0);

    renderCartItems();
  }

  function renderCartItems() {
    el.cartItemsContainer.replaceChildren();
    state.cart.forEach((item, index) => {
      const card = document.createElement("div");
      card.className = "cart-item-card";

      const top = document.createElement("div");
      top.className = "cart-item-top";

      const info = document.createElement("div");
      const title = document.createElement("div");
      title.className = "cart-item-title";
      title.textContent = item.name;
      info.appendChild(title);

      if (item.option) {
        const opt = document.createElement("div");
        opt.className = "cart-item-option";
        opt.textContent = `Opção: ${item.option}`;
        info.appendChild(opt);
      }

      if (item.note) {
        const note = document.createElement("div");
        note.className = "cart-item-note";
        note.textContent = `Obs: ${item.note}`;
        info.appendChild(note);
      }

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "cart-item-remove";
      removeBtn.setAttribute("aria-label", "Remover item");
      removeBtn.textContent = "×";
      removeBtn.addEventListener("click", () => {
        state.cart.splice(index, 1);
        syncCartUI();
      });

      top.appendChild(info);
      top.appendChild(removeBtn);

      const bottom = document.createElement("div");
      bottom.className = "cart-item-bottom";

      const stepper = document.createElement("div");
      stepper.className = "qty-stepper";

      const minus = document.createElement("button");
      minus.type = "button";
      minus.className = "qty-btn";
      minus.textContent = "−";
      minus.addEventListener("click", () => {
        if (item.qty > 1) {
          item.qty -= 1;
        } else {
          state.cart.splice(index, 1);
        }
        syncCartUI();
      });

      const val = document.createElement("span");
      val.className = "qty-value";
      val.textContent = String(item.qty);

      const plus = document.createElement("button");
      plus.type = "button";
      plus.className = "qty-btn";
      plus.textContent = "+";
      plus.addEventListener("click", () => {
        item.qty += 1;
        syncCartUI();
      });

      stepper.appendChild(minus);
      stepper.appendChild(val);
      stepper.appendChild(plus);

      const price = document.createElement("span");
      price.className = "cart-item-price";
      price.textContent = formatCurrency(item.price * item.qty);

      bottom.appendChild(stepper);
      bottom.appendChild(price);

      card.appendChild(top);
      card.appendChild(bottom);
      el.cartItemsContainer.appendChild(card);
    });
  }

  function addCurrentProductToCart() {
    const product = state.activeProduct;
    if (!product || !product.in_stock) return;

    const note = el.modalNoteInput.value.trim();
    const existing = state.cart.find(
      (item) =>
        item.product_id === product.id &&
        item.option === state.modalOption &&
        item.note === note
    );

    if (existing) {
      existing.qty += state.modalQty;
    } else {
      state.cart.push({
        product_id: product.id,
        name: product.name,
        option: state.modalOption,
        price: product.price,
        qty: state.modalQty,
        note
      });
    }

    state.deliveryMethod = el.quickDeliverySelect.value || state.deliveryMethod;
    state.paymentMethod = el.quickPaymentSelect.value || state.paymentMethod;
    renderCartOptionPills();
    syncCartUI();
    closeProductModal();
    showToast("Adicionado ao pedido! Continue vendo as opções.");
  }

  async function refreshCartProducts() {
    if (state.cart.length === 0) return;
    try {
      const response = await fetch(URLS.apiProducts, { cache: "no-store" });
      if (!response.ok) return;
      const data = await response.json();
      const previous = JSON.stringify(state.cart);
      state.cart = state.cart.flatMap((item) => {
        const product = data.products.find((p) => p.id === item.product_id);
        if (!product || !product.in_stock) return [];
        if (product.options.length && !product.options.some((o) => o.name === item.option && o.available !== false)) return [];
        if (!product.options.length && item.option) return [];
        return [{ ...item, name: product.name, price: product.price }];
      });
      syncCartUI();
      if (previous !== JSON.stringify(state.cart)) {
        showToast("Sacola atualizada: preços atuais e apenas itens disponíveis.");
      }
    } catch {
      // O servidor ainda validará preços e disponibilidade ao gerar o pedido.
    }
  }

  function openCartDrawer() {
    refreshCartProducts();
    el.cartDrawerBackdrop.classList.remove("hidden");
    document.body.classList.add("modal-open");
  }

  function closeCartDrawer() {
    el.cartDrawerBackdrop.classList.add("hidden");
    if (el.productModalBackdrop.classList.contains("hidden")) {
      document.body.classList.remove("modal-open");
    }
  }

  async function requestWhatsappOrder(orderPayload, copyOnly = false) {
    // Open during the click, before fetch, so browsers allow the new tab.
    const whatsappTab = copyOnly ? null : window.open("about:blank", "_blank");
    if (whatsappTab) {
      whatsappTab.opener = null;
      whatsappTab.document.title = "Abrindo WhatsApp";
      whatsappTab.document.body.textContent = "Preparando seu pedido para abrir no WhatsApp…";
    }
    try {
      const res = await fetch(URLS.apiWhatsappOrder, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(orderPayload)
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        if (whatsappTab && !whatsappTab.closed) whatsappTab.close();
        showToast(data.error || "Não foi possível gerar o pedido.");
        return;
      }

      if (copyOnly) {
        copyTextToClipboard(data.message_text, "Resumo do pedido copiado!");
        return;
      }

      const whatsappUrl = new URL(data.whatsapp_url);
      if (whatsappUrl.protocol !== "https:" || whatsappUrl.hostname !== "wa.me") {
        throw new Error("Link do WhatsApp inválido.");
      }
      if (whatsappTab && !whatsappTab.closed) {
        whatsappTab.location.replace(whatsappUrl.href);
      } else {
        showToast("Clique para abrir seu pedido no WhatsApp em outra aba: ");
        const link = document.createElement("a");
        link.href = whatsappUrl.href;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = "Abrir WhatsApp";
        el.toast.appendChild(link);
        clearTimeout(state.toastTimer);
      }
    } catch {
      if (whatsappTab && !whatsappTab.closed) whatsappTab.close();
      showToast("Falha de conexão com o servidor Flask.");
    }
  }

  function copyTextToClipboard(text, successMsg) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        () => showToast(successMsg),
        () => fallbackCopy(text, successMsg)
      );
    } else {
      fallbackCopy(text, successMsg);
    }
  }

  function fallbackCopy(text, successMsg) {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    try {
      document.execCommand("copy");
      showToast(successMsg);
    } catch {
      showToast("Não foi possível copiar automaticamente.");
    }
    document.body.removeChild(area);
  }

  async function openProductById(productId, pushRoute = true) {
    try {
      const res = await fetch(`${URLS.apiProducts}/${encodeURIComponent(productId)}`, { cache: "no-store" });
      const data = await res.json();
      if (data.ok && data.product) {
        openProductModal(data.product, pushRoute);
      } else {
        showToast("Este produto não está mais disponível na vitrine.");
      }
    } catch {
      showToast("Produto não encontrado.");
    }
  }

  function bindEvents() {
    el.categoryBar.addEventListener("click", (e) => {
      const btn = e.target.closest(".category-chip");
      if (!btn) return;
      state.activeCategory = btn.dataset.category || "all";
      updateCategoryButtons();
      fetchFilteredProducts();
    });

    el.searchInput.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      el.clearSearchBtn.classList.toggle("hidden", !state.searchQuery);
      clearTimeout(state.searchDebounce);
      state.searchDebounce = setTimeout(fetchFilteredProducts, 180);
    });

    el.clearSearchBtn.addEventListener("click", () => {
      state.searchQuery = "";
      el.searchInput.value = "";
      el.clearSearchBtn.classList.add("hidden");
      fetchFilteredProducts();
      el.searchInput.focus();
    });

    el.resetFilterBtn.addEventListener("click", resetCatalogFilters);
    el.emptyResetBtn.addEventListener("click", resetCatalogFilters);

    // Delegação no grid (funciona tanto para HTML do servidor quanto para filtros AJAX)
    el.productsGrid.addEventListener("click", (e) => {
      const link = e.target.closest("[data-open-product]");
      const card = e.target.closest(".product-card");
      const productId = link?.dataset.openProduct || card?.dataset.productId;
      if (!productId) return;
      e.preventDefault();
      openProductById(productId, true);
    });

    el.productsGrid.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" && e.key !== " ") return;
      const card = e.target.closest(".product-card");
      if (!card) return;
      e.preventDefault();
      openProductById(card.dataset.productId, true);
    });

    // Tela Flutuante do Produto
    el.modalBackBtn.addEventListener("click", () => closeProductModal(true));
    el.modalCloseBtn.addEventListener("click", () => closeProductModal(true));
    el.productModalBackdrop.addEventListener("click", (e) => {
      if (e.target === el.productModalBackdrop) closeProductModal(true);
    });

    el.copyProductLinkBtn.addEventListener("click", () => {
      if (!state.activeProduct) return;
      const link = `${window.location.origin}/produto/${encodeURIComponent(state.activeProduct.id)}`;
      copyTextToClipboard(link, "Link direto do produto copiado!");
    });

    el.modalQtyMinus.addEventListener("click", () => {
      if (state.modalQty > 1) {
        state.modalQty -= 1;
        updateModalQtyUI();
      }
    });

    el.modalQtyPlus.addEventListener("click", () => {
      state.modalQty += 1;
      updateModalQtyUI();
    });

    el.addToCartFromModalBtn.addEventListener("click", addCurrentProductToCart);

    el.directWhatsappOrderBtn.addEventListener("click", () => {
      if (!state.activeProduct) return;
      requestWhatsappOrder({
        items: [
          {
            product_id: state.activeProduct.id,
            option: state.modalOption,
            qty: state.modalQty,
            note: el.modalNoteInput.value.trim()
          }
        ],
        delivery_method: el.quickDeliverySelect.value,
        payment_method: el.quickPaymentSelect.value,
        customer_address: el.modalNoteInput.value.trim()
      });
    });

    // Sacola Flutuante
    el.openCartHeaderBtn.addEventListener("click", openCartDrawer);
    el.openCartFloatingBtn.addEventListener("click", openCartDrawer);
    el.cartBackBtn.addEventListener("click", closeCartDrawer);
    el.cartCloseBtn.addEventListener("click", closeCartDrawer);
    el.cartEmptyBackBtn.addEventListener("click", closeCartDrawer);

    el.cartDrawerBackdrop.addEventListener("click", (e) => {
      if (e.target === el.cartDrawerBackdrop) closeCartDrawer();
    });

    el.clearCartBtn.addEventListener("click", () => {
      state.cart = [];
      syncCartUI();
      showToast("Sacola limpa.");
    });

    const persistCustomer = () => {
      saveJson(STORAGE_KEYS.CUSTOMER, {
        name: el.customerNameInput.value.trim(),
        address: el.customerAddressInput.value.trim()
      });
    };
    el.customerNameInput.addEventListener("input", persistCustomer);
    el.customerAddressInput.addEventListener("input", persistCustomer);

    const buildCartPayload = () => ({
      items: state.cart.map((item) => ({
        product_id: item.product_id,
        option: item.option,
        qty: item.qty,
        note: item.note
      })),
      delivery_method: state.deliveryMethod,
      payment_method: state.paymentMethod,
      customer_name: el.customerNameInput.value.trim(),
      customer_address: el.customerAddressInput.value.trim(),
      notes: el.cartNotesInput.value.trim()
    });

    el.checkoutWhatsappBtn.addEventListener("click", () => {
      if (state.cart.length === 0) return;
      if (state.deliveryMethod === "entrega" && !el.customerAddressInput.value.trim()) {
        showToast("Informe o endereço para entrega ou selecione Retirada.");
        el.customerAddressInput.focus();
        return;
      }
      persistCustomer();
      requestWhatsappOrder(buildCartPayload(), false);
    });

    el.copyOrderTextBtn.addEventListener("click", () => {
      if (state.cart.length === 0) return;
      requestWhatsappOrder(buildCartPayload(), true);
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        if (!el.productModalBackdrop.classList.contains("hidden")) {
          closeProductModal(true);
        } else if (!el.cartDrawerBackdrop.classList.contains("hidden")) {
          closeCartDrawer();
        }
      }
    });

    window.addEventListener("popstate", () => {
      if (window.location.pathname.startsWith("/produto/")) {
        const id = decodeURIComponent(window.location.pathname.replace("/produto/", ""));
        openProductById(id, false);
      } else if (!el.productModalBackdrop.classList.contains("hidden")) {
        closeProductModal(false);
      }
    });
  }

  initTheme();
  initCheckoutOptions();
  syncCartUI();
  bindEvents();
  refreshCartProducts();

  if (APP.initialProduct) {
    openProductModal(APP.initialProduct, false);
  }
})();
