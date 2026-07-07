document.addEventListener('DOMContentLoaded', function() {
    const productSearch = document.getElementById('product-search');
    const productGrid = document.getElementById('product-grid');
    const cartItems = document.getElementById('cart-items');
    const cartTotal = document.getElementById('cart-total');
    const checkoutBtn = document.getElementById('checkout-btn');
    const cartEmptyMsg = document.getElementById('cart-empty-msg');

    let allProducts = [];
    let cart = [];

    // Fetch products from the API
    fetch('/pos/api/products')
        .then(response => response.json())
        .then(data => {
            allProducts = data.map(p => ({ id: p[0], name: p[1], price: p[2], stock: p[3], image_url: p[4] }));
            renderProducts(allProducts);
        });

    function renderProducts(productsToRender) {
        productGrid.innerHTML = '';
        productsToRender.forEach(product => {
            // Construct the correct path to the local image
            const imageUrl = `/static/uploads/${product.image_url}`;

            const cardHtml = `
                <div class="col">
                    <div class="card h-100 product-card" data-product-id="${product.id}" style="cursor: pointer;">
                        <img src="${imageUrl}" class="card-img-top" alt="${product.name}" style="height: 120px; object-fit: cover;">
                        <div class="card-body p-2">
                            <h6 class="card-title small">${product.name}</h6>
                            <p class="card-text fw-bold">$${product.price.toFixed(2)}</p>
                        </div>
                    </div>
                </div>
            `;
            productGrid.insertAdjacentHTML('beforeend', cardHtml);
        });

        document.querySelectorAll('.product-card').forEach(card => {
            card.addEventListener('click', () => {
                const productId = parseInt(card.dataset.productId);
                const product = allProducts.find(p => p.id === productId);
                addToCart(product);
            });
        });
    }

    function addToCart(product) {
        if (product.stock <= 0) {
            alert(`Sorry, "${product.name}" is out of stock.`);
            return;
        }

        const existingItem = cart.find(item => item.id === product.id);
        if (existingItem) {
            if (existingItem.quantity < product.stock) {
                existingItem.quantity++;
            } else {
                alert(`No more stock available for "${product.name}".`);
            }
        } else {
            cart.push({ id: product.id, name: product.name, price: product.price, quantity: 1, stock: product.stock });
        }
        renderCart();
    }

    function renderCart() {
        cartItems.innerHTML = '';
        let total = 0;

        if (cart.length === 0) {
            cartEmptyMsg.style.display = 'block';
        } else {
            cartEmptyMsg.style.display = 'none';
            cart.forEach((item, index) => {
                const itemHtml = `
                    <div class="list-group-item d-flex justify-content-between align-items-center">
                        <div>
                            <div class="fw-bold">${item.name}</div>
                            <small class="text-muted">$${item.price.toFixed(2)} x ${item.quantity}</small>
                        </div>
                        <div class="fw-bold">$${(item.price * item.quantity).toFixed(2)}</div>
                    </div>
                `;
                cartItems.insertAdjacentHTML('beforeend', itemHtml);
                total += item.price * item.quantity;
            });
        }
        cartTotal.textContent = total.toFixed(2);
    }

    productSearch.addEventListener('input', (e) => {
        const searchTerm = e.target.value.toLowerCase();
        const filteredProducts = allProducts.filter(p => p.name.toLowerCase().includes(searchTerm));
        renderProducts(filteredProducts);
    });

    checkoutBtn.addEventListener('click', () => {
        if (cart.length === 0) {
            alert('Your cart is empty.');
            return;
        }

        fetch('/pos/api/checkout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ cart: cart })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('Checkout successful!');
                cart = [];
                renderCart();
                fetch('/pos/api/products')
                    .then(res => res.json())
                    .then(apiData => {
                        allProducts = apiData.map(p => ({ id: p[0], name: p[1], price: p[2], stock: p[3], image_url: p[4] }));
                        renderProducts(allProducts);
                    });
            } else {
                alert(`Error: ${data.error}`);
            }
        });
    });

    renderCart();
});
