all: up

up :
	docker compose  up -d
down: 
	docker compose down -v

stop: 
	docker compose stop

start: 
	docker compose start 

clean : stop
	docker compose rm ${docker ps}
fclean: clean 
	docker compose rmi -v


re :  fclean all

