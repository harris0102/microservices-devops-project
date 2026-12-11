FROM node:18-alpine
WORKDIR /usr/local/app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
EXPOSE 80
CMD ["node", "server.js"]