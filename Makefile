all: up

up: docker compose -d up

down: docker compose down -v

stop: docker compose stop

start: docker compose start 

clean : stop
	docker compose rm ${docker ps}
fclean: clean 
	docker compose prune -v


re :  fclean all

