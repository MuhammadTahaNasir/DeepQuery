import tensorflow as tf
from tensorflow.keras import layers, models, regularizers

def build_deepquery_ann(input_dim: int = 14) -> tf.keras.Model:
    """Builds an L-Layer Feedforward Artificial Neural Network (MLP) for Query Ranking."""
    inputs = layers.Input(shape=(input_dim,), name="query_features")

    # Layer 1: Dense 128 + BatchNorm + ReLU + Dropout
    x = layers.Dense(
        128,
        kernel_initializer='he_uniform',
        kernel_regularizer=regularizers.l2(0.001),
        name="dense_1"
    )(inputs)
    x = layers.BatchNormalization(name="batch_norm_1")(x)
    x = layers.Activation('relu', name="relu_1")(x)
    x = layers.Dropout(0.3, name="dropout_1")(x)

    # Layer 2: Dense 64 + BatchNorm + ReLU + Dropout
    x = layers.Dense(
        64,
        kernel_initializer='he_uniform',
        kernel_regularizer=regularizers.l2(0.001),
        name="dense_2"
    )(x)
    x = layers.BatchNormalization(name="batch_norm_2")(x)
    x = layers.Activation('relu', name="relu_2")(x)
    x = layers.Dropout(0.2, name="dropout_2")(x)

    # Layer 3: Dense 32 + LeakyReLU
    x = layers.Dense(
        32,
        kernel_initializer='he_uniform',
        name="dense_3"
    )(x)
    x = layers.LeakyReLU(alpha=0.1, name="leaky_relu_3")(x)

    # Layer 4: Output Layer (Sigmoid activation in [0, 1])
    outputs = layers.Dense(1, activation='sigmoid', name="score_output")(x)

    model = models.Model(inputs=inputs, outputs=outputs, name="DeepQuery_ANN")
    
    # Adam Optimizer with lr=0.001
    optimizer = tf.keras.optimizers.Adam(learning_rate=0.001)
    
    # Loss: Mean Squared Error
    model.compile(
        optimizer=optimizer,
        loss='mean_squared_error',
        metrics=['mean_absolute_error', 'root_mean_squared_error']
    )
    
    return model

if __name__ == "__main__":
    model = build_deepquery_ann(14)
    model.summary()
