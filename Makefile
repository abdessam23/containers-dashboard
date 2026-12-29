.PHONY: all up down stop start clean fclean re

all: up

up:
	docker compose up --build -d

down:
	docker compose down -v

stop:
	docker compose stop

start:
	docker compose start

clean: stop
	docker compose rm --force --stop --volumes

fclean: clean
	docker compose down --rmi all --volumes --remove-orphans

re: fclean all

