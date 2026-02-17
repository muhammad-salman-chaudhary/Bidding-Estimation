SERVER_IP := 172.206.24.99
SERVER_USER := azureuser
SSH_KEY := ./sku-mapper-vm_key.pem
SSH_OPTS := $(if $(SSH_KEY),-i $(SSH_KEY),)

APP_DIR_REMOTE := /home/$(SERVER_USER)/app

FRONTEND_DIR := frontend
BACKEND_DIR := backend
DIST_DIR := dist


.PHONY: help clean prepare-dist

dev:
	cd frontend && npm run dev

help:
	@echo "Usage: make [target]"
	@echo "Targets:"
	@echo "  all             Build, package, sync, and run remote deploy script (default)"
	@echo "  build-frontend  Build the React frontend"
	@echo "  package         Package frontend and backend into $(DIST_DIR)/"
	@echo "  sync            Sync $(DIST_DIR)/ to the remote server"
	@echo "  deploy-remote   Run the deploy.sh script on the remote server"
	@echo "  clean           Remove the $(DIST_DIR)/ directory"

prepare-dist:
	@echo "--> Preparing distribution directory..."
	@mkdir -p $(DIST_DIR)/backend
	@mkdir -p $(DIST_DIR)/frontend_build

clean:
	@echo "--> Cleaning up distribution directory..."
	@rm -rf $(DIST_DIR)

.PHONY: build-frontend package-backend package-frontend package-scripts package

build-frontend:
	@echo "--> Building frontend application..."
	@cd $(FRONTEND_DIR) && npm install && npm run build

package-backend: prepare-dist
	@echo "--> Packaging backend application..."
	@cd $(BACKEND_DIR) && \
		uv export > requirements.txt
	rsync -a --delete \
		--exclude 'db.sqlite3' \
		--exclude '.venv' \
		--exclude '__pycache__' \
		--exclude '.git' \
		--exclude '*.pyc' \
		--exclude 'staticfiles' \
		--exclude 'mediafiles' \
		--exclude '.env' \
		$(BACKEND_DIR)/ $(DIST_DIR)/backend/
	@echo "..."

package-frontend: prepare-dist build-frontend
	@echo "--> Packaging frontend build..."
	cp -R $(FRONTEND_DIR)/dist/. $(DIST_DIR)/frontend_build/

package-scripts: prepare-dist
	@echo "--> Packaging deployment scripts..."
	cp deploy.sh $(DIST_DIR)/

package: package-backend package-frontend package-scripts
	@echo "--> Packaging complete."

.PHONY: sync deploy-remote all

sync: package
	@echo "--> Syncing files to $(SERVER_USER)@$(SERVER_IP):$(APP_DIR_REMOTE)..."
	rsync -avzPh --delete \
		-e "ssh $(SSH_OPTS)" \
		$(DIST_DIR)/ \
		$(SERVER_USER)@$(SERVER_IP):$(APP_DIR_REMOTE)

deploy-remote:
	@echo "--> Running deployment script on $(SERVER_USER)@$(SERVER_IP)..."
	ssh $(SSH_OPTS) -t $(SERVER_USER)@$(SERVER_IP) \
		"cd $(APP_DIR_REMOTE) && bash deploy.sh"

all: sync deploy-remote
	@echo "--> Deployment finished."

.DEFAULT_GOAL := all
