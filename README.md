# ELORA – A Signature of Style

An e-commerce website for jewellery, handbags, sunglasses and watches.

## Overview

The application provides an online shopping experience for customers and an administration panel for managing products and orders. Payment is by Cash on Delivery.

## Features

### Customer
- User registration and authentication
- Product search, filtering and sorting
- Curated collections and style recommendations
- Shopping cart and wishlist
- Checkout, order history and order cancellation

### Administrator
- Product, price and stock management
- Order tracking and status updates

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Django |
| Database | SQLite |
| Communication | JSON API |

## Security

- Passwords stored as secure hashes
- CSRF protection on requests
- Server-side calculation of order totals
- Limits on repeated failed sign-in attempts

## Project Structure

```
elora/       Project configuration and URL routing
shop/        Models, views, admin and tests
frontend/    User interface
manage.py    Django management utility
```


Developed as a CodeAlpha project.
