from socket import timeout
from confluent_kafka.admin import AdminClient
from confluent_kafka.cimpl import NewTopic


admin = AdminClient({"bootstrap.servers":"ec2-18-205-6-227.compute-1.amazonaws.com:9092"})

def create_topic(topic_name:str):
    topics = [NewTopic(topic_name,num_partitions=3,replication_factor=1)]
    futures = admin.create_topics(topics)

    for topic, f in futures.items():
        try:
            f.result()
            print(f"Topic created: {topic}")
        except Exception as e:
            print(f"unable to create topic {topic}: {e}")

def gettopiccount():
    md = admin.list_topics(timeout=10)
    for topic, p in md.topics.items():
        print(f"topic: {topic}, partition:{len(p.partitions)}")

def getpartitionmetadata():
    try:
        md = admin.list_topics(timeout=10)
        for topic, p in md.topics.items():
            for partition_id, partition_metadata in sorted(p.partitions.items()):
                leader_id = partition_metadata.leader
                leader_broker = md.brokers.get(leader_id)

                if leader_broker:
                    leader_details = f"Broker {leader_id} ({leader_broker.host}:{leader_broker.port})"
                else:
                    leader_details = f"Broker {leader_id} (Unavailable / No Leader)"

            print(
                f"  topic: {topic} ->"
                f"Partition: {partition_id} | "
                f"Leader: {leader_details} | "
                f"Replicas: {partition_metadata.replicas} | "
                f"ISR: {partition_metadata.isrs}"
            )


    except Exception as e:
        print(f"failed to get describe topic: {e}")

# create_topic("orders")
# gettopiccount
getpartitionmetadata()