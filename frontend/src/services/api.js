import axios from 'axios';

export const api = axios.create({
    baseURL: import.meta.env.VITE_API_URL || 'https://hostel-wifi-smart-dns.onrender.com',
    timeout: 60000
});